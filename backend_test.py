#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for ERP SERAMA
Tests all CRUD operations and business logic for the construction ERP system
"""

import requests
import json
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

class ERPBackendTester:
    def __init__(self, base_url="https://reform-tracker.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api"
        self.token = None
        self.user_data = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        
        # Test data storage
        self.created_ids = {
            'cliente': None,
            'presupuesto': None,
            'obra': None,
            'gasto': None,
            'factura': None,
            'pago': None,
            'incidencia': None,
            'pendiente': None
        }

    def log_test(self, name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        
        self.test_results.append({
            'name': name,
            'success': success,
            'details': details,
            'response_data': response_data
        })

    def make_request(self, method: str, endpoint: str, data: Dict = None, params: Dict = None) -> tuple:
        """Make HTTP request with proper headers"""
        url = f"{self.api_base}/{endpoint.lstrip('/')}"
        headers = {'Content-Type': 'application/json'}
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, params=params, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)
            else:
                return False, None, f"Unsupported method: {method}"
            
            return True, response, None
        except Exception as e:
            return False, None, str(e)

    def test_auth_register(self):
        """Test user registration"""
        test_email = f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}@serama.es"
        data = {
            "email": test_email,
            "password": "test123",
            "nombre": "Usuario Test"
        }
        
        success, response, error = self.make_request('POST', '/auth/register', data)
        if not success:
            self.log_test("Auth - Register", False, f"Request failed: {error}")
            return False
        
        if response.status_code == 201 or response.status_code == 200:
            try:
                result = response.json()
                if 'access_token' in result:
                    self.log_test("Auth - Register", True, "User registered successfully")
                    return True
                else:
                    self.log_test("Auth - Register", False, "No access token in response")
                    return False
            except:
                self.log_test("Auth - Register", False, "Invalid JSON response")
                return False
        else:
            self.log_test("Auth - Register", False, f"Status: {response.status_code}, Response: {response.text}")
            return False

    def test_auth_login_correct(self):
        """Test login with correct credentials"""
        data = {
            "email": "job@serama.es",
            "password": "test123"
        }
        
        success, response, error = self.make_request('POST', '/auth/login', data)
        if not success:
            self.log_test("Auth - Login (Correct)", False, f"Request failed: {error}")
            return False
        
        if response.status_code == 200:
            try:
                result = response.json()
                if 'access_token' in result:
                    self.token = result['access_token']
                    self.user_data = result.get('user', {})
                    self.log_test("Auth - Login (Correct)", True, "Login successful")
                    return True
                else:
                    self.log_test("Auth - Login (Correct)", False, "No access token in response")
                    return False
            except:
                self.log_test("Auth - Login (Correct)", False, "Invalid JSON response")
                return False
        else:
            self.log_test("Auth - Login (Correct)", False, f"Status: {response.status_code}, Response: {response.text}")
            return False

    def test_auth_login_incorrect(self):
        """Test login with incorrect credentials"""
        data = {
            "email": "job@serama.es",
            "password": "wrongpassword"
        }
        
        success, response, error = self.make_request('POST', '/auth/login', data)
        if not success:
            self.log_test("Auth - Login (Incorrect)", False, f"Request failed: {error}")
            return False
        
        if response.status_code == 401:
            self.log_test("Auth - Login (Incorrect)", True, "Correctly rejected invalid credentials")
            return True
        else:
            self.log_test("Auth - Login (Incorrect)", False, f"Expected 401, got {response.status_code}")
            return False

    def test_clientes_crud(self):
        """Test complete CRUD operations for Clientes"""
        if not self.token:
            self.log_test("Clientes - CRUD", False, "No auth token available")
            return False
        
        # CREATE
        cliente_data = {
            "nombre": "Cliente Test ERP",
            "telefono": "600123456",
            "email": "cliente@test.com",
            "direccion": "Calle Test 123, Barcelona",
            "notas": "Cliente de prueba para testing"
        }
        
        success, response, error = self.make_request('POST', '/clientes', cliente_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Clientes - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            cliente = response.json()
            self.created_ids['cliente'] = cliente['id']
            self.log_test("Clientes - Create", True, f"Cliente created with ID: {cliente['id']}")
        except:
            self.log_test("Clientes - Create", False, "Invalid response format")
            return False
        
        # READ (List)
        success, response, error = self.make_request('GET', '/clientes')
        if not success or response.status_code != 200:
            self.log_test("Clientes - List", False, f"List failed: {error or response.text}")
            return False
        
        try:
            clientes = response.json()
            if isinstance(clientes, list) and len(clientes) > 0:
                self.log_test("Clientes - List", True, f"Found {len(clientes)} clientes")
            else:
                self.log_test("Clientes - List", False, "No clientes found")
                return False
        except:
            self.log_test("Clientes - List", False, "Invalid response format")
            return False
        
        # READ (Get specific)
        success, response, error = self.make_request('GET', f'/clientes/{self.created_ids["cliente"]}')
        if not success or response.status_code != 200:
            self.log_test("Clientes - Get", False, f"Get failed: {error or response.text}")
            return False
        
        self.log_test("Clientes - Get", True, "Cliente retrieved successfully")
        
        # UPDATE
        update_data = {
            "nombre": "Cliente Test ERP Actualizado",
            "telefono": "600123456",
            "email": "cliente_updated@test.com",
            "direccion": "Calle Test 456, Barcelona",
            "notas": "Cliente actualizado"
        }
        
        success, response, error = self.make_request('PUT', f'/clientes/{self.created_ids["cliente"]}', update_data)
        if not success or response.status_code != 200:
            self.log_test("Clientes - Update", False, f"Update failed: {error or response.text}")
            return False
        
        self.log_test("Clientes - Update", True, "Cliente updated successfully")
        
        return True

    def test_presupuestos_crud(self):
        """Test Presupuestos CRUD with items and status changes"""
        if not self.token or not self.created_ids['cliente']:
            self.log_test("Presupuestos - CRUD", False, "Missing auth token or cliente")
            return False
        
        # CREATE with items
        presupuesto_data = {
            "cliente_id": self.created_ids['cliente'],
            "titulo": "Reforma Baño Completa",
            "descripcion": "Reforma integral del baño principal",
            "items": [
                {"descripcion": "Azulejos", "cantidad": 20, "precio_unitario": 15.50},
                {"descripcion": "Mano de obra", "cantidad": 1, "precio_unitario": 800.00},
                {"descripcion": "Sanitarios", "cantidad": 1, "precio_unitario": 450.00}
            ],
            "total": 1560.00,
            "validez_dias": 30,
            "notas": "Presupuesto de prueba"
        }
        
        success, response, error = self.make_request('POST', '/presupuestos', presupuesto_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Presupuestos - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            presupuesto = response.json()
            self.created_ids['presupuesto'] = presupuesto['id']
            self.log_test("Presupuestos - Create", True, f"Presupuesto created: {presupuesto.get('numero', 'N/A')}")
        except:
            self.log_test("Presupuestos - Create", False, "Invalid response format")
            return False
        
        # LIST
        success, response, error = self.make_request('GET', '/presupuestos')
        if not success or response.status_code != 200:
            self.log_test("Presupuestos - List", False, f"List failed: {error or response.text}")
            return False
        
        self.log_test("Presupuestos - List", True, "Presupuestos listed successfully")
        
        # Change status to 'enviado'
        success, response, error = self.make_request('PUT', f'/presupuestos/{self.created_ids["presupuesto"]}/estado', params={'estado': 'enviado'})
        if not success or response.status_code != 200:
            self.log_test("Presupuestos - Change Status", False, f"Status change failed: {error or response.text}")
            return False
        
        self.log_test("Presupuestos - Change Status", True, "Status changed to 'enviado'")
        
        # Change status to 'aceptado'
        success, response, error = self.make_request('PUT', f'/presupuestos/{self.created_ids["presupuesto"]}/estado', params={'estado': 'aceptado'})
        if not success or response.status_code != 200:
            self.log_test("Presupuestos - Accept", False, f"Accept failed: {error or response.text}")
            return False
        
        self.log_test("Presupuestos - Accept", True, "Presupuesto accepted")
        
        return True

    def test_presupuesto_pdf(self):
        """Test PDF generation for presupuesto"""
        if not self.token or not self.created_ids['presupuesto']:
            self.log_test("Presupuestos - PDF", False, "Missing auth token or presupuesto")
            return False
        
        # Test PDF endpoint
        url = f"{self.api_base}/presupuestos/{self.created_ids['presupuesto']}/pdf"
        headers = {'Authorization': f'Bearer {self.token}'}
        
        try:
            response = requests.get(url, headers=headers, timeout=30)
            if response.status_code == 200 and response.headers.get('content-type') == 'application/pdf':
                self.log_test("Presupuestos - PDF", True, "PDF generated successfully")
                return True
            else:
                self.log_test("Presupuestos - PDF", False, f"PDF generation failed: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Presupuestos - PDF", False, f"PDF request failed: {str(e)}")
            return False

    def test_obras_crud(self):
        """Test Obras CRUD and status changes"""
        if not self.token or not self.created_ids['cliente']:
            self.log_test("Obras - CRUD", False, "Missing auth token or cliente")
            return False
        
        # CREATE
        obra_data = {
            "cliente_id": self.created_ids['cliente'],
            "presupuesto_id": self.created_ids.get('presupuesto'),
            "titulo": "Reforma Integral Piso",
            "direccion": "Calle Ejemplo 123, Barcelona",
            "descripcion": "Reforma completa de piso de 80m2",
            "fecha_inicio": "2024-01-15",
            "fecha_fin_prevista": "2024-03-15",
            "presupuesto_previsto": 15000.00,
            "notas": "Obra de prueba"
        }
        
        success, response, error = self.make_request('POST', '/obras', obra_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Obras - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            obra = response.json()
            self.created_ids['obra'] = obra['id']
            self.log_test("Obras - Create", True, f"Obra created: {obra.get('numero', 'N/A')}")
        except:
            self.log_test("Obras - Create", False, "Invalid response format")
            return False
        
        # LIST
        success, response, error = self.make_request('GET', '/obras')
        if not success or response.status_code != 200:
            self.log_test("Obras - List", False, f"List failed: {error or response.text}")
            return False
        
        self.log_test("Obras - List", True, "Obras listed successfully")
        
        # Change status to 'en_curso'
        success, response, error = self.make_request('PUT', f'/obras/{self.created_ids["obra"]}/estado', params={'estado': 'en_curso'})
        if not success or response.status_code != 200:
            self.log_test("Obras - Start", False, f"Start failed: {error or response.text}")
            return False
        
        self.log_test("Obras - Start", True, "Obra started (en_curso)")
        
        return True

    def test_gastos_crud(self):
        """Test Gastos CRUD"""
        if not self.token or not self.created_ids['obra']:
            self.log_test("Gastos - CRUD", False, "Missing auth token or obra")
            return False
        
        # CREATE
        gasto_data = {
            "obra_id": self.created_ids['obra'],
            "proveedor": "Materiales Barcelona SL",
            "concepto": "Azulejos y cemento",
            "importe": 450.75,
            "fecha": "2024-01-20",
            "categoria": "material",
            "factura_proveedor": "FAC-2024-001",
            "notas": "Compra inicial de materiales"
        }
        
        success, response, error = self.make_request('POST', '/gastos', gasto_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Gastos - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            gasto = response.json()
            self.created_ids['gasto'] = gasto['id']
            self.log_test("Gastos - Create", True, f"Gasto created: {gasto_data['concepto']}")
        except:
            self.log_test("Gastos - Create", False, "Invalid response format")
            return False
        
        # LIST (all gastos)
        success, response, error = self.make_request('GET', '/gastos')
        if not success or response.status_code != 200:
            self.log_test("Gastos - List All", False, f"List failed: {error or response.text}")
            return False
        
        self.log_test("Gastos - List All", True, "All gastos listed successfully")
        
        # LIST (by obra)
        success, response, error = self.make_request('GET', '/gastos', params={'obra_id': self.created_ids['obra']})
        if not success or response.status_code != 200:
            self.log_test("Gastos - List by Obra", False, f"List by obra failed: {error or response.text}")
            return False
        
        self.log_test("Gastos - List by Obra", True, "Gastos by obra listed successfully")
        
        return True

    def test_facturas_crud(self):
        """Test Facturas CRUD with items and status changes"""
        if not self.token or not self.created_ids['obra'] or not self.created_ids['cliente']:
            self.log_test("Facturas - CRUD", False, "Missing auth token, obra or cliente")
            return False
        
        # CREATE
        factura_data = {
            "obra_id": self.created_ids['obra'],
            "cliente_id": self.created_ids['cliente'],
            "concepto": "Factura por reforma baño - Fase 1",
            "items": [
                {"descripcion": "Demolición", "cantidad": 1, "precio_unitario": 300.00},
                {"descripcion": "Instalación fontanería", "cantidad": 1, "precio_unitario": 500.00},
                {"descripcion": "Azulejos", "cantidad": 15, "precio_unitario": 12.50}
            ],
            "subtotal": 987.50,
            "iva": 21,
            "total": 1194.88,
            "fecha_emision": "2024-01-25",
            "fecha_vencimiento": "2024-02-25",
            "notas": "Primera factura de la obra"
        }
        
        success, response, error = self.make_request('POST', '/facturas', factura_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Facturas - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            factura = response.json()
            self.created_ids['factura'] = factura['id']
            self.log_test("Facturas - Create", True, f"Factura created: {factura.get('numero', 'N/A')}")
        except:
            self.log_test("Facturas - Create", False, "Invalid response format")
            return False
        
        # LIST
        success, response, error = self.make_request('GET', '/facturas')
        if not success or response.status_code != 200:
            self.log_test("Facturas - List", False, f"List failed: {error or response.text}")
            return False
        
        self.log_test("Facturas - List", True, "Facturas listed successfully")
        
        # Change status to 'enviada'
        success, response, error = self.make_request('PUT', f'/facturas/{self.created_ids["factura"]}/estado', params={'estado': 'enviada'})
        if not success or response.status_code != 200:
            self.log_test("Facturas - Send", False, f"Send failed: {error or response.text}")
            return False
        
        self.log_test("Facturas - Send", True, "Factura marked as sent")
        
        # Change status to 'cobrada'
        success, response, error = self.make_request('PUT', f'/facturas/{self.created_ids["factura"]}/estado', params={'estado': 'cobrada'})
        if not success or response.status_code != 200:
            self.log_test("Facturas - Collect", False, f"Collect failed: {error or response.text}")
            return False
        
        self.log_test("Facturas - Collect", True, "Factura marked as collected")
        
        return True

    def test_factura_pdf(self):
        """Test PDF generation for factura"""
        if not self.token or not self.created_ids['factura']:
            self.log_test("Facturas - PDF", False, "Missing auth token or factura")
            return False
        
        # Test PDF endpoint
        url = f"{self.api_base}/facturas/{self.created_ids['factura']}/pdf"
        headers = {'Authorization': f'Bearer {self.token}'}
        
        try:
            response = requests.get(url, headers=headers, timeout=30)
            if response.status_code == 200 and response.headers.get('content-type') == 'application/pdf':
                self.log_test("Facturas - PDF", True, "PDF generated successfully")
                return True
            else:
                self.log_test("Facturas - PDF", False, f"PDF generation failed: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("Facturas - PDF", False, f"PDF request failed: {str(e)}")
            return False

    def test_pagos_crud(self):
        """Test Pagos CRUD and status changes"""
        if not self.token:
            self.log_test("Pagos - CRUD", False, "Missing auth token")
            return False
        
        # CREATE
        pago_data = {
            "proveedor": "Electricista López SL",
            "concepto": "Instalación eléctrica completa",
            "importe": 850.00,
            "fecha_vencimiento": "2024-02-15",
            "obra_id": self.created_ids.get('obra'),
            "notas": "Pago por instalación eléctrica"
        }
        
        success, response, error = self.make_request('POST', '/pagos', pago_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Pagos - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            pago = response.json()
            self.created_ids['pago'] = pago['id']
            self.log_test("Pagos - Create", True, f"Pago created: {pago_data['concepto']}")
        except:
            self.log_test("Pagos - Create", False, "Invalid response format")
            return False
        
        # LIST
        success, response, error = self.make_request('GET', '/pagos')
        if not success or response.status_code != 200:
            self.log_test("Pagos - List", False, f"List failed: {error or response.text}")
            return False
        
        self.log_test("Pagos - List", True, "Pagos listed successfully")
        
        # Mark as paid
        success, response, error = self.make_request('PUT', f'/pagos/{self.created_ids["pago"]}/estado', params={'estado': 'pagado', 'fecha_pago': '2024-02-10'})
        if not success or response.status_code != 200:
            self.log_test("Pagos - Mark Paid", False, f"Mark paid failed: {error or response.text}")
            return False
        
        self.log_test("Pagos - Mark Paid", True, "Pago marked as paid")
        
        return True

    def test_incidencias_crud(self):
        """Test Incidencias CRUD and resolution"""
        if not self.token or not self.created_ids['obra']:
            self.log_test("Incidencias - CRUD", False, "Missing auth token or obra")
            return False
        
        # CREATE
        incidencia_data = {
            "obra_id": self.created_ids['obra'],
            "titulo": "Problema con fontanería",
            "descripcion": "Se detectó una fuga en la tubería principal",
            "gravedad": "alta",
            "estado": "abierta"
        }
        
        success, response, error = self.make_request('POST', '/incidencias', incidencia_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Incidencias - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            incidencia = response.json()
            self.created_ids['incidencia'] = incidencia['id']
            self.log_test("Incidencias - Create", True, f"Incidencia created: {incidencia_data['titulo']}")
        except:
            self.log_test("Incidencias - Create", False, "Invalid response format")
            return False
        
        # LIST (all)
        success, response, error = self.make_request('GET', '/incidencias')
        if not success or response.status_code != 200:
            self.log_test("Incidencias - List All", False, f"List failed: {error or response.text}")
            return False
        
        self.log_test("Incidencias - List All", True, "All incidencias listed successfully")
        
        # LIST (by obra)
        success, response, error = self.make_request('GET', '/incidencias', params={'obra_id': self.created_ids['obra']})
        if not success or response.status_code != 200:
            self.log_test("Incidencias - List by Obra", False, f"List by obra failed: {error or response.text}")
            return False
        
        self.log_test("Incidencias - List by Obra", True, "Incidencias by obra listed successfully")
        
        # UPDATE to resolved
        update_data = {
            "obra_id": self.created_ids['obra'],
            "titulo": "Problema con fontanería",
            "descripcion": "Se detectó una fuga en la tubería principal",
            "gravedad": "alta",
            "estado": "resuelta",
            "resolucion": "Se reparó la tubería y se verificó el funcionamiento",
            "fecha_resolucion": "2024-01-22"
        }
        
        success, response, error = self.make_request('PUT', f'/incidencias/{self.created_ids["incidencia"]}', update_data)
        if not success or response.status_code != 200:
            self.log_test("Incidencias - Resolve", False, f"Resolve failed: {error or response.text}")
            return False
        
        self.log_test("Incidencias - Resolve", True, "Incidencia marked as resolved")
        
        return True

    def test_pendientes_crud(self):
        """Test Pendientes CRUD and completion"""
        if not self.token:
            self.log_test("Pendientes - CRUD", False, "Missing auth token")
            return False
        
        # CREATE
        pendiente_data = {
            "titulo": "Revisar instalación eléctrica",
            "descripcion": "Verificar que todos los puntos de luz funcionan correctamente",
            "obra_id": self.created_ids.get('obra'),
            "prioridad": "alta",
            "fecha_limite": "2024-02-01"
        }
        
        success, response, error = self.make_request('POST', '/pendientes', pendiente_data)
        if not success or response.status_code not in [200, 201]:
            self.log_test("Pendientes - Create", False, f"Create failed: {error or response.text}")
            return False
        
        try:
            pendiente = response.json()
            self.created_ids['pendiente'] = pendiente['id']
            self.log_test("Pendientes - Create", True, f"Pendiente created: {pendiente_data['titulo']}")
        except:
            self.log_test("Pendientes - Create", False, "Invalid response format")
            return False
        
        # LIST
        success, response, error = self.make_request('GET', '/pendientes')
        if not success or response.status_code != 200:
            self.log_test("Pendientes - List", False, f"List failed: {error or response.text}")
            return False
        
        self.log_test("Pendientes - List", True, "Pendientes listed successfully")
        
        # Mark as completed
        success, response, error = self.make_request('PUT', f'/pendientes/{self.created_ids["pendiente"]}/completar')
        if not success or response.status_code != 200:
            self.log_test("Pendientes - Complete", False, f"Complete failed: {error or response.text}")
            return False
        
        self.log_test("Pendientes - Complete", True, "Pendiente marked as completed")
        
        return True

    def test_dashboard_stats(self):
        """Test Dashboard statistics"""
        if not self.token:
            self.log_test("Dashboard - Stats", False, "Missing auth token")
            return False
        
        # Get dashboard stats
        success, response, error = self.make_request('GET', '/dashboard/stats')
        if not success or response.status_code != 200:
            self.log_test("Dashboard - Stats", False, f"Stats failed: {error or response.text}")
            return False
        
        try:
            stats = response.json()
            required_fields = ['cobros_pendientes', 'facturas_vencidas', 'presupuestos_sin_respuesta', 
                             'obras_activas', 'obras_en_riesgo', 'pagos_proximos', 'gastos_mes', 
                             'pendientes_activos', 'total_clientes']
            
            missing_fields = [field for field in required_fields if field not in stats]
            if missing_fields:
                self.log_test("Dashboard - Stats", False, f"Missing fields: {missing_fields}")
                return False
            
            self.log_test("Dashboard - Stats", True, f"Stats loaded with {len(stats)} metrics")
        except:
            self.log_test("Dashboard - Stats", False, "Invalid response format")
            return False
        
        # Get obras resumen
        success, response, error = self.make_request('GET', '/dashboard/obras-resumen')
        if not success or response.status_code != 200:
            self.log_test("Dashboard - Obras Resumen", False, f"Obras resumen failed: {error or response.text}")
            return False
        
        self.log_test("Dashboard - Obras Resumen", True, "Obras resumen loaded successfully")
        
        # Get actividad reciente
        success, response, error = self.make_request('GET', '/dashboard/actividad-reciente')
        if not success or response.status_code != 200:
            self.log_test("Dashboard - Actividad", False, f"Actividad failed: {error or response.text}")
            return False
        
        self.log_test("Dashboard - Actividad", True, "Recent activity loaded successfully")
        
        return True

    def cleanup_test_data(self):
        """Clean up created test data"""
        print("\n🧹 Cleaning up test data...")
        
        cleanup_order = ['incidencia', 'pendiente', 'gasto', 'factura', 'pago', 'obra', 'presupuesto', 'cliente']
        
        for entity_type in cleanup_order:
            entity_id = self.created_ids.get(entity_type)
            if entity_id:
                endpoint_map = {
                    'cliente': '/clientes',
                    'presupuesto': '/presupuestos',
                    'obra': '/obras',
                    'gasto': '/gastos',
                    'factura': '/facturas',
                    'pago': '/pagos',
                    'incidencia': '/incidencias',
                    'pendiente': '/pendientes'
                }
                
                endpoint = endpoint_map.get(entity_type)
                if endpoint:
                    success, response, error = self.make_request('DELETE', f'{endpoint}/{entity_id}')
                    if success and response.status_code in [200, 204]:
                        print(f"✅ Deleted {entity_type}: {entity_id}")
                    else:
                        print(f"⚠️  Failed to delete {entity_type}: {entity_id}")

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting ERP SERAMA Backend API Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Authentication tests
        print("\n📋 Testing Authentication...")
        self.test_auth_register()
        login_success = self.test_auth_login_correct()
        self.test_auth_login_incorrect()
        
        if not login_success:
            print("❌ Cannot continue without valid authentication")
            return self.get_summary()
        
        # CRUD tests
        print("\n📋 Testing CRUD Operations...")
        self.test_clientes_crud()
        self.test_presupuestos_crud()
        self.test_presupuesto_pdf()
        self.test_obras_crud()
        self.test_gastos_crud()
        self.test_facturas_crud()
        self.test_factura_pdf()
        self.test_pagos_crud()
        self.test_incidencias_crud()
        self.test_pendientes_crud()
        
        # Dashboard tests
        print("\n📋 Testing Dashboard...")
        self.test_dashboard_stats()
        
        # Cleanup
        self.cleanup_test_data()
        
        return self.get_summary()

    def get_summary(self):
        """Get test summary"""
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("❌ Some tests failed. Check details above.")
            failed_tests = [test for test in self.test_results if not test['success']]
            print(f"\n❌ Failed tests ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
            return False

def main():
    """Main test execution"""
    tester = ERPBackendTester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())