from pydantic import BaseModel
from typing import Dict, Any, Optional, List

class CaptchaImage(BaseModel):
    """Modelo para la imagen del captcha"""
    base64: str
    content_type: str
    src: str

class CaptchaDiv(BaseModel):
    """Modelo para el div del captcha"""
    html: str
    class_: Optional[list] = None
    id: Optional[str] = None
    
    class Config:
        fields = {'class_': 'class'}

class CaptchaResponse(BaseModel):
    """Modelo para la respuesta completa del captcha"""
    session_id: str
    captcha_image: CaptchaImage
    captcha_div: CaptchaDiv
    hidden_fields: Dict[str, str]
    cookies: Dict[str, str]
    timestamp: Optional[str] = None
    status: str

class CaptchaStatusResponse(BaseModel):
    """Modelo para la respuesta del estado del captcha"""
    status: str
    message: str

class LoginRequest(BaseModel):
    """Modelo para la solicitud de login"""
    session_id: str
    boleta: str
    password: str
    captcha_code: str
    hidden_fields: Dict[str, str]
    cookies: Dict[str, str]



class PeriodoOption(BaseModel):
    value: str
    text: str

class PlanOption(BaseModel):
    value: str
    text: str
    periodos: Optional[List[PeriodoOption]] = None

class CarreraOption(BaseModel):
    value: str
    text: str
    planes: Optional[List[PlanOption]] = None

class CarreraInfo(BaseModel):
    """Modelo para información de carrera"""
    carreras: List[CarreraOption]

class LoginResponse(BaseModel):
    """Modelo para la respuesta del login"""
    status: str
    message: str
    session_id: str
    carrera_info: Optional[CarreraInfo] = None