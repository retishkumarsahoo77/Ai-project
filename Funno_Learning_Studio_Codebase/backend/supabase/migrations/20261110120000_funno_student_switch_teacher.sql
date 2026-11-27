-- Students sign in, choose one teacher studio, and may later switch to another
-- using that teacher's private code. The student row always points at one
-- classroom, so classroom-scoped policies expose one teacher at a time.
create or replace function private.join_class(invite_code text, learner_name text)
returns bigint
language plpgsql
security definer
set search_path = ''
as $$
declare
  current_user_id uuid := (select auth.uid());
  target public.classrooms%rowtype;
  existing_student_id bigint;
  existing_classroom_id bigint;
  new_student_id bigint;
  normalized_code text := upper(trim(invite_code));
begin
  if current_user_id is null then
    raise exception 'Sign in first.' using errcode = '42501';
  end if;

  if normalized_code !~ '^[A-Z0-9]{6,12}$' then
    raise exception 'Enter the 6–12 character code shared by your teacher.'
      using errcode = '22023';
  end if;

  if learner_name is null or char_length(trim(learner_name)) not between 1 and 100 then
    raise exception 'Enter your name.' using errcode = '22023';
  end if;

  if not exists (
    select 1 from public.user_profiles p
    where p.id = current_user_id and p.role = 'student'
  ) then
    raise exception 'Only student accounts can join a teacher studio.'
      using errcode = '42501';
  end if;

  select c.* into target
  from public.classrooms c
  where c.join_code = normalized_code;

  if target.id is null then
    raise exception 'That teacher code was not found. Check it with your teacher.'
      using errcode = 'P0002';
  end if;

  select s.id, s.classroom_id
    into existing_student_id, existing_classroom_id
  from public.students s
  where s.auth_user_id = current_user_id
  for update;

  if existing_student_id is not null then
    if existing_classroom_id <> target.id then
      update public.students
      set classroom_id = target.id,
          grade = target.grade,
          course = target.course
      where id = existing_student_id and auth_user_id = current_user_id;
    end if;
    return existing_student_id;
  end if;

  insert into public.students
    (name, attendance, assessment, participation, auth_user_id, classroom_id, grade, course)
  values
    (trim(learner_name), 0, 0, 0, current_user_id, target.id, target.grade, target.course)
  returning id into new_student_id;

  return new_student_id;
end;
$$;

revoke all on function private.join_class(text, text) from public, anon;
grant usage on schema private to authenticated;
grant execute on function private.join_class(text, text) to authenticated;

create or replace function public.join_class(invite_code text, learner_name text)
returns bigint
language sql
security invoker
set search_path = ''
as $$
  select private.join_class(invite_code, learner_name);
$$;

revoke all on function public.join_class(text, text) from public, anon;
grant execute on function public.join_class(text, text) to authenticated;

-- Preserve past work in the database, but expose only rows belonging to the
-- learner's currently selected classroom.
drop policy if exists submissions_read_own_or_class_teacher on public.submissions;
create policy submissions_read_own_or_class_teacher on public.submissions for select to authenticated
  using (exists (
    select 1 from public.students s
    join public.assignments a on a.id = submissions.assignment_id and a.classroom_id = s.classroom_id
    where s.id = submissions.student_id
      and (s.auth_user_id = (select auth.uid()) or (select private.owns_classroom(s.classroom_id)))
  ));

drop policy if exists submissions_update_own_ungraded on public.submissions;
create policy submissions_update_own_ungraded on public.submissions for update to authenticated
  using (grade is null and teacher_feedback is null and status = 'submitted' and exists (
    select 1 from public.students s
    join public.assignments a on a.id = submissions.assignment_id and a.classroom_id = s.classroom_id
    where s.id = submissions.student_id and s.auth_user_id = (select auth.uid())
  )) with check (
    grade is null and teacher_feedback is null and graded_at is null and status = 'submitted'
    and exists (select 1 from public.students s where s.id = submissions.student_id and s.auth_user_id = (select auth.uid()) and s.name = student_name
      and exists (select 1 from public.assignments a where a.id = assignment_id and a.classroom_id = s.classroom_id))
    and (file_path is null or file_path like ('submissions/' || student_id::text || '/%'))
  );

drop policy if exists submissions_teacher_update on public.submissions;
create policy submissions_teacher_update on public.submissions for update to authenticated
  using (exists (
    select 1 from public.students s
    join public.assignments a on a.id = submissions.assignment_id and a.classroom_id = s.classroom_id
    where s.id = submissions.student_id and (select private.owns_classroom(s.classroom_id))
  )) with check (exists (
    select 1 from public.students s
    join public.assignments a on a.id = submissions.assignment_id and a.classroom_id = s.classroom_id
    where s.id = submissions.student_id and (select private.owns_classroom(s.classroom_id))
  ));

drop policy if exists submissions_teacher_delete on public.submissions;
create policy submissions_teacher_delete on public.submissions for delete to authenticated
  using (exists (
    select 1 from public.students s
    join public.assignments a on a.id = submissions.assignment_id and a.classroom_id = s.classroom_id
    where s.id = submissions.student_id and (select private.owns_classroom(s.classroom_id))
  ));

drop policy if exists quiz_results_read_own_or_class_teacher on public.quiz_results;
create policy quiz_results_read_own_or_class_teacher on public.quiz_results for select to authenticated
  using (exists (
    select 1 from public.students s
    join public.quizzes q on q.id = quiz_results.quiz_id and q.classroom_id = s.classroom_id
    where s.id = quiz_results.student_id
      and (s.auth_user_id = (select auth.uid()) or (select private.owns_classroom(s.classroom_id)))
  ));

drop policy if exists quiz_results_teacher_update on public.quiz_results;
create policy quiz_results_teacher_update on public.quiz_results for update to authenticated
  using (exists (
    select 1 from public.students s
    join public.quizzes q on q.id = quiz_results.quiz_id and q.classroom_id = s.classroom_id
    where s.id = quiz_results.student_id and (select private.owns_classroom(s.classroom_id))
  )) with check (exists (
    select 1 from public.students s
    join public.quizzes q on q.id = quiz_results.quiz_id and q.classroom_id = s.classroom_id
    where s.id = quiz_results.student_id and (select private.owns_classroom(s.classroom_id))
  ));

drop policy if exists quiz_results_teacher_delete on public.quiz_results;
create policy quiz_results_teacher_delete on public.quiz_results for delete to authenticated
  using (exists (
    select 1 from public.students s
    join public.quizzes q on q.id = quiz_results.quiz_id and q.classroom_id = s.classroom_id
    where s.id = quiz_results.student_id and (select private.owns_classroom(s.classroom_id))
  ));

notify pgrst, 'reload schema';
