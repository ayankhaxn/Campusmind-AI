from sqlalchemy import or_
from sqlalchemy.orm import Query, Session

from app import models


def can_access_document(
    db: Session,
    document: models.CampusDocument,
    user: models.User | None,
) -> bool:
    if user is None:
        return (
            document.doc_type != "note"
            and document.department_id is None
            and document.semester is None
        )

    if user.role in {"admin", "faculty"}:
        return True

    if user.role != "student":
        return False

    student = db.query(models.Student).filter(
        models.Student.user_id == user.id
    ).first()
    if document.department_id is not None and (
        student is None or document.department_id != student.department_id
    ):
        return False
    if document.semester is not None and (
        student is None or document.semester != student.semester
    ):
        return False
    return True


def filter_documents_for_user(
    query: Query,
    db: Session,
    user: models.User | None,
) -> Query:
    if user is None:
        return query.filter(
            models.CampusDocument.doc_type != "note",
            models.CampusDocument.department_id.is_(None),
            models.CampusDocument.semester.is_(None),
        )

    if user.role in {"admin", "faculty"}:
        return query

    if user.role != "student":
        return query.filter(False)

    student = db.query(models.Student).filter(
        models.Student.user_id == user.id
    ).first()
    if student is None:
        return query.filter(
            models.CampusDocument.department_id.is_(None),
            models.CampusDocument.semester.is_(None),
        )

    return query.filter(
        or_(
            models.CampusDocument.department_id.is_(None),
            models.CampusDocument.department_id == student.department_id,
        ),
        or_(
            models.CampusDocument.semester.is_(None),
            models.CampusDocument.semester == student.semester,
        ),
    )


def student_can_access_assignment(
    student: models.Student | None,
    assignment: models.Assignment,
) -> bool:
    return student is not None and (
        assignment.department_id is None
        or assignment.department_id == student.department_id
    ) and (
        assignment.semester is None
        or assignment.semester == student.semester
    )
