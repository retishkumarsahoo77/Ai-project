from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from engagement import classify_engagement
from models import Feedback, Student
from schemas import (
    FeedbackCreate,
    FeedbackResponse,
    StudentCreate,
    StudentResponse,
)

router = APIRouter(prefix="/api")


@router.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        ) from error

    return {"status": "ok", "database": "connected"}


@router.get("/students", response_model=list[StudentResponse])
def get_students(db: Session = Depends(get_db)):
    return db.query(Student).order_by(Student.id).all()


@router.post(
    "/students",
    response_model=StudentResponse,
    status_code=201,
)
def add_student(
    data: StudentCreate,
    db: Session = Depends(get_db),
):
    student = Student(**data.model_dump())
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@router.put(
    "/students/{student_id}",
    response_model=StudentResponse,
)
def update_student(
    student_id: int,
    data: StudentCreate,
    db: Session = Depends(get_db),
):
    student = db.get(Student, student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found",
        )

    student.name = data.name
    student.attendance = data.attendance
    student.assessment = data.assessment
    student.participation = data.participation

    db.commit()
    db.refresh(student)
    return student


@router.delete("/students/{student_id}", status_code=204)
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
):
    student = db.get(Student, student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found",
        )

    db.delete(student)
    db.commit()
    return Response(status_code=204)


@router.get("/students/{student_id}/engagement")
def get_engagement(
    student_id: int,
    db: Session = Depends(get_db),
):
    student = db.get(Student, student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found",
        )

    return classify_engagement(
        student.attendance,
        student.assessment,
        student.participation,
    )


@router.get("/admin/stats")
def admin_stats(db: Session = Depends(get_db)):
    students = db.query(Student).all()

    counts = {
        "High": 0,
        "Moderate": 0,
        "Low": 0,
        "Insufficient Data": 0,
    }

    for student in students:
        result = classify_engagement(
            student.attendance,
            student.assessment,
            student.participation,
        )
        counts[result["state"]] += 1

    feedback_count = db.query(Feedback).count()

    return {
        "student_count": len(students),
        "engagement_counts": counts,
        "feedback_count": feedback_count,
    }


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=201,
)
def submit_feedback(
    data: FeedbackCreate,
    db: Session = Depends(get_db),
):
    feedback = Feedback(**data.model_dump())
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback


@router.get("/feedback/summary")
def feedback_summary(db: Session = Depends(get_db)):
    records = db.query(Feedback).all()

    if not records:
        return {
            "count": 0,
            "average_rating": None,
        }

    average = sum(item.rating for item in records) / len(records)

    return {
        "count": len(records),
        "average_rating": round(average, 2),
    }
