# Ejemplo de uso de la API de Captcha

## Instalación de dependencias

```bash
pip install -r requirements.txt
```

## Ejecutar la API

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Endpoints disponibles

### 1. Obtener captcha del SAES
```
GET /captcha
```

**Respuesta:**
```json
{
  "session_id": "uuid-generado",
  "captcha_image": {
    "base64": "iVBORw0KGgoAAAANSUhEUgAA...", 
    "content_type": "image/png",
    "src": "https://www.saes.upiicsa.ipn.mx/captcha.aspx?id=12345"
  },
  "captcha_div": {
    "html": "<div class=\"LBD_CaptchaImageDiv\" id=\"c_default_ctl00_leftcolumn_loginuser_logincaptcha_CaptchaImageDiv\">...</div>",
    "class": ["LBD_CaptchaImageDiv"],
    "id": "c_default_ctl00_leftcolumn_loginuser_logincaptcha_CaptchaImageDiv"
  },
  "hidden_fields": {
    "__VIEWSTATE": "/wEPDwUKLTY4MDI5...",
    "__EVENTVALIDATION": "/wEWAwKl6s..."
  },
  "cookies": {
    "ASP.NET_SessionId": "2mxkp2..."
  },
  "timestamp": "Sat, 12 Oct 2025 10:00:00 GMT",
  "status": "success"
}
```

### 2. Refrescar captcha
```
GET /captcha/refresh
```

### 3. Estado del servicio
```
GET /captcha/status
```

**Respuesta:**
```json
{
  "status": "online",
  "message": "Servicio SAES disponible"
}
```

## Ejemplo de uso en JavaScript (Frontend)

```javascript
// Obtener captcha
async function getCaptcha() {
    try {
        const response = await fetch('http://localhost:8000/captcha');
        const data = await response.json();
        
        // Mostrar imagen del captcha
        const imgElement = document.createElement('img');
        imgElement.src = `data:${data.captcha_image.content_type};base64,${data.captcha_image.base64}`;
        document.getElementById('captcha-container').appendChild(imgElement);
        
        // Guardar información de sesión para envío posterior
        sessionStorage.setItem('captcha_session', JSON.stringify({
            session_id: data.session_id,
            hidden_fields: data.hidden_fields,
            cookies: data.cookies
        }));
        
        return data;
    } catch (error) {
        console.error('Error al obtener captcha:', error);
    }
}

// Verificar estado del servicio
async function checkCaptchaStatus() {
    try {
        const response = await fetch('http://localhost:8000/captcha/status');
        const status = await response.json();
        console.log('Estado del servicio:', status);
        return status;
    } catch (error) {
        console.error('Error al verificar estado:', error);
    }
}
```

## Ejemplo de uso en Python

```python
import requests
import base64
from PIL import Image
from io import BytesIO

def get_captcha():
    """Obtiene el captcha del SAES"""
    try:
        response = requests.get('http://localhost:8000/captcha')
        response.raise_for_status()
        data = response.json()
        
        # Decodificar imagen base64
        img_data = base64.b64decode(data['captcha_image']['base64'])
        img = Image.open(BytesIO(img_data))
        
        # Guardar imagen localmente (opcional)
        img.save(f"captcha_{data['session_id']}.png")
        
        print(f"Captcha obtenido con ID de sesión: {data['session_id']}")
        return data
        
    except requests.RequestException as e:
        print(f"Error al obtener captcha: {e}")
        return None

# Usar la función
captcha_data = get_captcha()
if captcha_data:
    print("Campos ocultos encontrados:", captcha_data['hidden_fields'].keys())
    print("Cookies de sesión:", captcha_data['cookies'].keys())
```

## Notas importantes

1. **Sesión única**: Cada llamada genera un nuevo `session_id` único para rastrear la sesión del captcha.

2. **Campos ocultos**: La respuesta incluye campos como `__VIEWSTATE` y `__EVENTVALIDATION` que son necesarios para enviar formularios al SAES.

3. **Cookies**: Se incluyen las cookies de sesión necesarias para mantener el estado con el servidor del SAES.

4. **Imagen en Base64**: La imagen del captcha se devuelve codificada en Base64 para facilitar su uso en frontends web.

5. **Timeout**: Las peticiones tienen un timeout de 10 segundos para evitar bloqueos.

6. **Manejo de errores**: La API incluye manejo robusto de errores con códigos HTTP apropiados.