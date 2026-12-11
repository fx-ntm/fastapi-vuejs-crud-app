from typing import Annotated

from auth.auth import current_user
from db.database import get_session
from fastapi import APIRouter, Depends, HTTPException
from models import Element, ElementRequest
from sqlmodel import Session, select

elements_router = APIRouter(prefix='/api/elements', tags=['elements'],
                            responses={404: {"description": "Not found"}},
                            dependencies=[Depends(current_user)])
current_user_dependency = Depends(current_user)


# Read Items
@elements_router.get('/')
def get_elements(db: Annotated[Session, Depends(get_session)]):
    elements = db.exec(select(Element)).all()
    return {"elements": elements}

# Create Items
@elements_router.post('/create/', status_code=201)
def create_element(data: ElementRequest, db: Annotated[Session, Depends(get_session)]):
    element = Element(name=data.name, description=data.description)
    db.add(element)
    db.commit()
    db.refresh(element)
    return {"message": "Element created", "element": element}

# Update Items
@elements_router.put('/update/{element_id}')
def update_element(element_id: int, data: ElementRequest, db: Annotated[Session, Depends(get_session)]):
    element = db.exec(select(Element).where(Element.id == element_id)).first()
    if not element:
        raise HTTPException(status_code=404, detail="Element not found")
    else:
        element.name = data.name
        element.description = data.description
        db.commit()
        db.refresh(element)
        return {"message": "Element updated", "element": element}

# Delete Items
@elements_router.delete('/delete/{element_id}')
def delete_element(element_id: int, db: Annotated[Session, Depends(get_session)]):
    element = db.get(Element, element_id)
    if not element:
        raise HTTPException(status_code=404, detail="Element not found")
    db.delete(element)
    db.commit()
    return {"message": "Element deleted"}