from auth.auth import current_user
from fastapi import APIRouter, Depends

elements_router = APIRouter(prefix='/api/elements', tags=['elements'],
                            responses={404: {"description": "Not found"}},
                            dependencies=[Depends(current_user)])
current_user_dependency = Depends(current_user)

@elements_router.get('/')
def get_elements(user=current_user_dependency):
    return {"elements": []}