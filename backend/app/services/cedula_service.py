import re
import httpx
from bs4 import BeautifulSoup
from typing import Optional, Dict
from datetime import datetime

class CedulaService:
    """
    Servicio para validar y consultar cédulas dominicanas.
    - Validación con algoritmo de Luhn
    - Consulta a DGII para obtener nombre
    """

    # Cédulas especiales que no cumplen el algoritmo pero son válidas (emitidas por JCE)
    CEDULAS_ESPECIALES = [
        "00000000018", "00100929377", "00105606543", "00114272360",
        "00200145137", "00200## Cédulas con formato especial ##"
    ]

    DGII_URL = "https://dgii.gov.do/app/WebApps/ConsultasWeb2/ConsultasWeb/consultas/ciudadanos.aspx"
    MEGAPLUS_API_URL = "https://rnc.megaplus.com.do/api/consulta"

    @staticmethod
    def format_cedula(cedula: str) -> str:
        """Formatea cédula al formato XXX-XXXXXXX-X"""
        # Remover todo excepto números
        digits = re.sub(r'\D', '', cedula)

        if len(digits) == 11:
            return f"{digits[:3]}-{digits[3:10]}-{digits[10]}"
        return cedula

    @staticmethod
    def clean_cedula(cedula: str) -> str:
        """Retorna solo los dígitos de la cédula"""
        return re.sub(r'\D', '', cedula)

    @staticmethod
    def validate_luhn(cedula: str) -> bool:
        """
        Valida cédula dominicana usando el algoritmo de Luhn modificado.
        La cédula dominicana tiene 11 dígitos: XXX-XXXXXXX-X
        El último dígito es el verificador.
        """
        digits = CedulaService.clean_cedula(cedula)

        if len(digits) != 11:
            return False

        # Verificar que solo contiene números
        if not digits.isdigit():
            return False

        # Pesos para el algoritmo
        weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]

        total = 0
        for i in range(10):
            product = int(digits[i]) * weights[i]
            # Si el producto tiene dos dígitos, sumar los dígitos
            if product >= 10:
                product = (product // 10) + (product % 10)
            total += product

        # El dígito verificador
        check_digit = (10 - (total % 10)) % 10

        return check_digit == int(digits[10])

    @staticmethod
    def validate_format(cedula: str) -> Dict:
        """Valida el formato de la cédula"""
        digits = CedulaService.clean_cedula(cedula)

        if len(digits) != 11:
            return {
                "valid": False,
                "error": "La cédula debe tener 11 dígitos"
            }

        if not digits.isdigit():
            return {
                "valid": False,
                "error": "La cédula solo debe contener números"
            }

        # Verificar que no sea todo ceros
        if digits == "00000000000":
            return {
                "valid": False,
                "error": "Cédula inválida"
            }

        return {"valid": True}

    @staticmethod
    def validate(cedula: str) -> Dict:
        """
        Validación completa de cédula dominicana.
        Retorna: {
            "valid": bool,
            "formatted": str,
            "error": str (si hay error)
        }
        """
        # Validar formato
        format_result = CedulaService.validate_format(cedula)
        if not format_result["valid"]:
            return format_result

        digits = CedulaService.clean_cedula(cedula)
        formatted = CedulaService.format_cedula(cedula)

        # Verificar si es cédula especial
        if digits in CedulaService.CEDULAS_ESPECIALES:
            return {
                "valid": True,
                "formatted": formatted,
                "special": True
            }

        # Validar con algoritmo de Luhn
        if CedulaService.validate_luhn(cedula):
            return {
                "valid": True,
                "formatted": formatted,
                "special": False
            }

        return {
            "valid": False,
            "formatted": formatted,
            "error": "El dígito verificador no es válido"
        }

    @staticmethod
    async def consultar_megaplus(cedula: str) -> Dict:
        """
        Consulta la API de Megaplus para obtener información del ciudadano.
        API gratuita que consulta datos de la DGII en tiempo real.
        """
        digits = CedulaService.clean_cedula(cedula)

        if len(digits) != 11:
            return {"success": False, "error": "Cédula inválida"}

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    CedulaService.MEGAPLUS_API_URL,
                    params={"rnc": digits}
                )

                if response.status_code == 200:
                    data = response.json()
                    # La API retorna datos del contribuyente
                    nombre = data.get('nombre') or data.get('razon_social') or data.get('nombre_comercial')
                    estado = data.get('estado', 'ACTIVO')

                    if nombre:
                        return {
                            "success": True,
                            "cedula": CedulaService.format_cedula(cedula),
                            "nombre": nombre.strip().upper(),
                            "estado": estado,
                            "actividad": data.get('actividad_economica'),
                            "regimen": data.get('regimen_pagos'),
                            "fuente": "DGII (via Megaplus)",
                            "fecha_consulta": datetime.now().isoformat()
                        }

                elif response.status_code == 404:
                    return {
                        "success": False,
                        "error": "Cédula no encontrada en registros de DGII"
                    }

                return {
                    "success": False,
                    "error": f"Error en la consulta: {response.status_code}"
                }

        except httpx.TimeoutException:
            return {"success": False, "error": "Tiempo de espera agotado"}
        except Exception as e:
            return {"success": False, "error": f"Error de conexión: {str(e)}"}

    @staticmethod
    async def consultar_dgii(cedula: str) -> Dict:
        """
        Consulta información del ciudadano.
        Primero intenta con Megaplus API, si falla intenta scraping directo.
        """
        # Primero intentar con Megaplus (más rápido y confiable)
        result = await CedulaService.consultar_megaplus(cedula)

        if result.get('success'):
            return result

        # Si Megaplus falla, intentar scraping directo de DGII
        return await CedulaService._consultar_dgii_scraping(cedula)

    @staticmethod
    async def _consultar_dgii_scraping(cedula: str) -> Dict:
        """
        Consulta la DGII directamente mediante scraping.
        Fallback cuando la API de Megaplus no funciona.
        """
        digits = CedulaService.clean_cedula(cedula)

        if len(digits) != 11:
            return {"success": False, "error": "Cédula inválida"}

        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                # Primero obtener la página para conseguir el ViewState
                response = await client.get(CedulaService.DGII_URL)

                if response.status_code != 200:
                    return {"success": False, "error": "No se pudo conectar con DGII"}

                soup = BeautifulSoup(response.text, 'lxml')

                # Obtener campos ocultos necesarios para el POST
                viewstate = soup.find('input', {'name': '__VIEWSTATE'})
                viewstate_gen = soup.find('input', {'name': '__VIEWSTATEGENERATOR'})
                event_validation = soup.find('input', {'name': '__EVENTVALIDATION'})

                if not all([viewstate, viewstate_gen, event_validation]):
                    return {"success": False, "error": "Estructura de página cambió"}

                # Preparar datos del POST
                data = {
                    '__VIEWSTATE': viewstate.get('value', ''),
                    '__VIEWSTATEGENERATOR': viewstate_gen.get('value', ''),
                    '__EVENTVALIDATION': event_validation.get('value', ''),
                    'ctl00$cphMain$txtCedula': digits,
                    'ctl00$cphMain$btnBuscar': 'Buscar'
                }

                # Hacer la consulta
                headers = {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                }

                response = await client.post(
                    CedulaService.DGII_URL,
                    data=data,
                    headers=headers
                )

                if response.status_code != 200:
                    return {"success": False, "error": "Error en la consulta"}

                # Parsear respuesta
                soup = BeautifulSoup(response.text, 'lxml')

                # Buscar el resultado
                nombre_field = soup.find('span', {'id': 'cphMain_lblNombre'})
                estado_field = soup.find('span', {'id': 'cphMain_lblEstado'})

                if nombre_field and nombre_field.text.strip():
                    return {
                        "success": True,
                        "cedula": CedulaService.format_cedula(cedula),
                        "nombre": nombre_field.text.strip(),
                        "estado": estado_field.text.strip() if estado_field else "DESCONOCIDO",
                        "fuente": "DGII",
                        "fecha_consulta": datetime.now().isoformat()
                    }

                # Buscar mensaje de error
                error_field = soup.find('span', {'id': 'cphMain_lblError'})
                if error_field and error_field.text.strip():
                    return {
                        "success": False,
                        "error": error_field.text.strip()
                    }

                return {
                    "success": False,
                    "error": "No se encontró información para esta cédula"
                }

        except httpx.TimeoutException:
            return {"success": False, "error": "Tiempo de espera agotado"}
        except Exception as e:
            return {"success": False, "error": f"Error de conexión: {str(e)}"}

    @staticmethod
    def get_info_from_cedula(cedula: str) -> Dict:
        """
        Extrae información básica de la cédula según su estructura.
        Los primeros 3 dígitos indican el municipio de emisión.
        """
        digits = CedulaService.clean_cedula(cedula)

        if len(digits) != 11:
            return {}

        municipio_code = digits[:3]

        # Algunos códigos de municipios conocidos
        municipios = {
            "001": "Distrito Nacional",
            "002": "Santiago de los Caballeros",
            "003": "La Vega",
            "004": "San Cristóbal",
            "005": "San Pedro de Macorís",
            "006": "San Francisco de Macorís",
            "007": "Puerto Plata",
            "008": "La Romana",
            "009": "Barahona",
            "010": "Moca",
            "011": "Bonao",
            "012": "Higüey",
            "013": "San Juan de la Maguana",
            "014": "Azua",
            "015": "Mao",
            "016": "Cotuí",
            "017": "Nagua",
            "018": "Baní",
            "402": "Santo Domingo Este",
        }

        return {
            "codigo_municipio": municipio_code,
            "municipio_emision": municipios.get(municipio_code, "Desconocido"),
            "secuencia": digits[3:10],
            "digito_verificador": digits[10]
        }
