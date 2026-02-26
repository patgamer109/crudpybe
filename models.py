from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class InsertCategoryRequest(BaseModel):
    tokenid: str
    description: str = Field(..., min_length=1, max_length=255)


class InsertClientRequest(BaseModel):
    tokenid: str
    description: str = Field(..., min_length=1, max_length=255)
    phoneNumber: str = Field(..., min_length=1, max_length=20)
    email: str
    category: int


class ResponseMessage(BaseModel):
    resultStatus: str
    resultCode: int
    resultDesc: str


class GetClientRequest(BaseModel):
    tokenid: int
    code: int


class GetClientResponse(BaseModel):
    resultStatus: str
    resultCode: int
    resultDesc: str
    description: Optional[str] = None
    phoneNumber: Optional[str] = None
    email: Optional[str] = None
    category: Optional[int] = None
    descCategory: Optional[str] = None


class GetCategoryResponse(BaseModel):
    resultStatus: str
    resultCode: int
    resultDesc: str
    description: Optional[str] = None


class GiveMeNewTokenRequest(BaseModel):
    email: str
    pwd: str


class TokenResponse(BaseModel):
    resultStatus: str
    resultCode: int
    resultDesc: str
    tokenid: Optional[str] = None


class DeleteCategoryRequest(BaseModel):
    tokenid: str
    code: int


class DeleteClientRequest(BaseModel):
    tokenid: str
    code: int


class ModifyClientRequest(BaseModel):
    tokenid: str
    code: int
    description: str = Field(..., min_length=1, max_length=255)
    phoneNumber: str = Field(..., min_length=1, max_length=20)
    category: int


class ModifyClientResponse(BaseModel):
    resultStatus: str
    resultCode: int
    resultDesc: str


class ModifyCategoryRequest(BaseModel):
    tokenid: str
    code: int
    description: str = Field(..., min_length=1, max_length=255)


class ModifyCategoryResponse(BaseModel):
    resultStatus: str
    resultCode: int
    resultDesc: str
