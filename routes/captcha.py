import requests
import time
import base64
from fastapi import APIRouter, HTTPException
from bs4 import BeautifulSoup
import json
import uuid
from typing import Dict, Any
from schemas.captcha import CaptchaResponse, CaptchaStatusResponse, LoginRequest, LoginResponse, CarreraInfo, CarreraOption

router = APIRouter()

@router.get("/captcha", response_model=CaptchaResponse)
async def get_captcha() -> CaptchaResponse:
    """
    Extrae el captcha de la página del SAES y devuelve la información necesaria
    junto con el contenido del div en formato JSON.
    """
    try:
        # URL del SAES
        saes_url = "https://www.saes.upiicsa.ipn.mx/"
        
        # Crear una sesión para mantener cookies
        session = requests.Session()
        
        # Headers para simular un navegador
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # Realizar petición GET a la página principal
        response = session.get(saes_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Parsear el HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Buscar el div del captcha
        captcha_div = soup.find('div', {
            'class': 'LBD_CaptchaImageDiv',
            'id': 'c_default_ctl00_leftcolumn_loginuser_logincaptcha_CaptchaImageDiv'
        })
        
        if not captcha_div:
            raise HTTPException(status_code=404, detail="No se pudo encontrar el div del captcha")
        
        # Buscar la imagen del captcha dentro del div
        captcha_img = captcha_div.find('img')
        if not captcha_img:
            raise HTTPException(status_code=404, detail="No se pudo encontrar la imagen del captcha")
        
        # Obtener la URL de la imagen del captcha
        img_src = captcha_img.get('src')
        if not img_src:
            raise HTTPException(status_code=404, detail="No se pudo obtener la URL de la imagen del captcha")
        
        # Si la URL es relativa, convertirla a absoluta
        if img_src.startswith('/'):
            img_src = f"https://www.saes.upiicsa.ipn.mx{img_src}"
        elif img_src.startswith('./'):
            img_src = f"https://www.saes.upiicsa.ipn.mx/{img_src[2:]}"
        elif not img_src.startswith('http'):
            img_src = f"https://www.saes.upiicsa.ipn.mx/{img_src}"
        
        # Descargar la imagen del captcha
        img_response = session.get(img_src, headers=headers, timeout=10)
        img_response.raise_for_status()
        
        # Convertir la imagen a base64
        img_base64 = base64.b64encode(img_response.content).decode('utf-8')
        
        # Obtener el content-type de la imagen
        content_type = img_response.headers.get('content-type', 'image/png')
        
        # Generar un ID único para esta sesión de captcha
        session_id = str(uuid.uuid4())
        
        # Buscar campos ocultos importantes (como ViewState, EventValidation, etc.)
        hidden_fields = {}
        for input_tag in soup.find_all('input', {'type': 'hidden'}):
            name = input_tag.get('name')
            value = input_tag.get('value', '')
            if name:
                hidden_fields[name] = value
        
        # Preparar la respuesta
        captcha_data = {
            "session_id": session_id,
            "captcha_image": {
                "base64": img_base64,
                "content_type": content_type,
                "src": img_src
            },
            "captcha_div": {
                "html": str(captcha_div),
                "class": captcha_div.get('class'),
                "id": captcha_div.get('id')
            },
            "hidden_fields": hidden_fields,
            "cookies": dict(session.cookies),
            "timestamp": response.headers.get('date'),
            "status": "success"
        }
        
        return captcha_data
        
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Error al conectar con SAES: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error interno del servidor: {str(e)}")


@router.get("/captcha/refresh", response_model=CaptchaResponse)
async def refresh_captcha() -> CaptchaResponse:
    """
    Refresca el captcha obteniendo uno nuevo desde el SAES.
    Esta función es útil cuando el captcha actual ha expirado o no es legible.
    """
    return await get_captcha()


@router.get("/captcha/status", response_model=CaptchaStatusResponse)
async def captcha_status() -> CaptchaStatusResponse:
    """
    Endpoint para verificar el estado del servicio de captcha.
    """
    try:
        # Realizar una petición simple para verificar que SAES está disponible
        response = requests.get("https://www.saes.upiicsa.ipn.mx/", timeout=5)
        if response.status_code == 200:
            return {"status": "online", "message": "Servicio SAES disponible"}
        else:
            return {"status": "unavailable", "message": f"SAES respondió con código {response.status_code}"}
    except requests.RequestException:
        return {"status": "offline", "message": "No se pudo conectar con SAES"}


@router.post("/captcha/login", response_model=LoginResponse)
async def login_saes(login_data: LoginRequest) -> LoginResponse:
    """
    Realiza el login en el SAES usando la información del captcha y credenciales del usuario,
    luego extrae la información del mapa curricular (carreras, planes de estudio, periodos).
    """
    try:
        # Crear una sesión nueva
        session = requests.Session()
        
        # Restaurar las cookies de la sesión del captcha
        for cookie_name, cookie_value in login_data.cookies.items():
            session.cookies.set(cookie_name, cookie_value)
        
        # Headers para simular un navegador
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate, br',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Origin': 'https://www.saes.upiicsa.ipn.mx',
            'Connection': 'keep-alive',
            'Referer': 'https://www.saes.upiicsa.ipn.mx/',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # Preparar los datos del formulario de login
        form_data = {
            'ctl00$leftColumn$LoginUser$UserName': login_data.boleta,
            'ctl00$leftColumn$LoginUser$Password': login_data.password,
            'ctl00$leftColumn$LoginUser$CaptchaCodeTextBox': login_data.captcha_code,
            'ctl00$leftColumn$LoginUser$LoginButton': 'Entrar',
        }
        
        # Agregar los campos ocultos
        form_data.update(login_data.hidden_fields)
        
        # Realizar el POST de login
        login_url = "https://www.saes.upiicsa.ipn.mx/default.aspx"
        login_response = session.post(login_url, data=form_data, headers=headers, timeout=15, allow_redirects=True)
        
        # Verificar si el login fue exitoso
        if login_response.status_code != 200:
            raise HTTPException(
                status_code=401, 
                detail=f"Error en el login: código de estado {login_response.status_code}"
            )
        
        # Verificar si hay mensaje de error en la página de respuesta
        soup_login = BeautifulSoup(login_response.content, 'html.parser')
        error_message = soup_login.find('span', {'id': 'ctl00_leftColumn_LoginUser_FailureText'})
        if error_message and error_message.text.strip():
            return LoginResponse(
                status="error",
                message=f"Login fallido: {error_message.text.strip()}",
                session_id=login_data.session_id,
                carrera_info=None
            )
        
        # Navegar a la página del mapa curricular
        mapa_curricular_url = "https://www.saes.upiicsa.ipn.mx/Academica/mapa_curricular.aspx"
        mapa_response = session.get(mapa_curricular_url, headers=headers, timeout=15)
        
        if mapa_response.status_code != 200:
            raise HTTPException(
                status_code=500,
                detail=f"Error al acceder al mapa curricular: código {mapa_response.status_code}"
            )
        
    # Parsear el HTML del mapa curricular
        soup = BeautifulSoup(mapa_response.content, 'html.parser')
        
        # Extraer el select de carreras
        select_carrera = soup.find('select', {'name': 'ctl00$mainCopy$Filtro$cboCarrera'})
        if not select_carrera:
            raise HTTPException(status_code=404, detail="No se encontró el select de carreras")

        carreras = []
        def extract_hidden_fields(soup_doc: BeautifulSoup) -> dict:
            fields = {}
            for input_tag in soup_doc.find_all('input', {'type': 'hidden'}):
                name = input_tag.get('name')
                value = input_tag.get('value', '')
                if name:
                    fields[name] = value
            return fields

        current_hidden = extract_hidden_fields(soup)
        carrera_select_name = 'ctl00$mainCopy$Filtro$cboCarrera'
        plan_select_name = 'ctl00$mainCopy$Filtro$cboPlanEstud'
        periodo_select_name = 'ctl00$mainCopy$Filtro$lsNoPeriodos'

        for option in select_carrera.find_all('option'):
            carrera_value = option.get('value', '')
            carrera_text = option.text.strip()
            if not carrera_value or not carrera_text:
                continue
            planes = []
            try:
                # POST para seleccionar la carrera
                post_data = {
                    **current_hidden,
                    '__EVENTTARGET': carrera_select_name,
                    '__EVENTARGUMENT': '',
                    carrera_select_name: carrera_value,
                }

                resp_carrera = session.post(
                    mapa_curricular_url,
                    data=post_data,
                    headers=headers,
                    timeout=15,
                    allow_redirects=True,
                )
                if resp_carrera.status_code != 200:
                    carreras.append({'value': carrera_value, 'text': carrera_text, 'planes': []})
                    continue
                soup_carrera = BeautifulSoup(resp_carrera.content, 'html.parser')
                current_hidden = extract_hidden_fields(soup_carrera)
                # Pequeña pausa para estabilidad de sesión/servidor
                time.sleep(0.2)
                select_plan = soup_carrera.find('select', {'name': plan_select_name})
                if select_plan:
                    for plan_option in select_plan.find_all('option'):
                        plan_value = plan_option.get('value', '')
                        plan_text = plan_option.text.strip()
                        if not plan_value or not plan_text:
                            continue
                        periodos = []
                        try:
                            post_data_plan = {
                                **current_hidden,
                                '__EVENTTARGET': plan_select_name,
                                '__EVENTARGUMENT': '',
                                carrera_select_name: carrera_value,
                                plan_select_name: plan_value,
                            }

                            resp_plan = session.post(
                                mapa_curricular_url,
                                data=post_data_plan,
                                headers=headers,
                                timeout=15,
                                allow_redirects=True,
                            )
                            if resp_plan.status_code == 200:
                                soup_plan = BeautifulSoup(resp_plan.content, 'html.parser')
                                select_periodo = soup_plan.find('select', {'name': periodo_select_name})
                                if select_periodo:
                                    for per_option in select_periodo.find_all('option'):
                                        per_value = per_option.get('value', '')
                                        per_text = per_option.text.strip()
                                        if per_value and per_text:
                                            periodos.append({'value': per_value, 'text': per_text})
                                # Pausa corta entre postbacks
                                time.sleep(0.15)
                        except requests.RequestException:
                            pass
                        # Agregar plan a la lista
                        planes.append({'value': plan_value, 'text': plan_text, 'periodos': periodos})
            except requests.RequestException:
                pass
            carreras.append({'value': carrera_value, 'text': carrera_text, 'planes': planes})

        # Crear el objeto de información de carrera
        carrera_info = CarreraInfo(
            carreras=[CarreraOption(**c) for c in carreras],
        )
        
        return LoginResponse(
            status="success",
            message="Login exitoso y datos del mapa curricular extraídos correctamente",
            session_id=login_data.session_id,
            carrera_info=carrera_info
        )
        
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Error de conexión con SAES: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error interno del servidor: {str(e)}")