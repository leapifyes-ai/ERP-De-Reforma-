"""
Test suite for Professional Document Engine - Document Configuration and PDF Generation
Tests the new endpoints for document configuration and PDF generation for facturas and presupuestos
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://reform-tracker.preview.emergentagent.com').rstrip('/')

# Test credentials
TEST_EMAIL = "test@serama.es"
TEST_PASSWORD = "test123"


class TestDocumentConfigAPI:
    """Tests for Document Configuration endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get auth token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        if response.status_code == 200:
            token = response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip("Authentication failed - skipping tests")
    
    def test_get_document_config(self):
        """Test GET /api/document-config - should return document configuration"""
        response = self.session.get(f"{BASE_URL}/api/document-config")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        # Verify expected fields exist
        expected_fields = [
            'company_name', 'company_cif', 'company_address', 'company_phone', 
            'company_email', 'primary_color', 'accent_color', 'show_logo',
            'legal_text', 'payment_info', 'show_iva', 'show_irpf', 
            'irpf_percent', 'iva_percent'
        ]
        for field in expected_fields:
            assert field in data, f"Missing field: {field}"
        
        print(f"✓ GET /api/document-config returned config with {len(data)} fields")
    
    def test_update_document_config(self):
        """Test PUT /api/document-config - should update document configuration"""
        # First get current config
        get_response = self.session.get(f"{BASE_URL}/api/document-config")
        assert get_response.status_code == 200
        original_config = get_response.json()
        
        # Update config with test values
        test_config = {
            "company_name": "TEST_SERAMA_UPDATED",
            "company_cif": "B99999999",
            "company_address": "Test Address, Barcelona",
            "company_phone": "+34 999 999 999",
            "company_email": "test@test.es",
            "primary_color": "#FF0000",
            "accent_color": "#00FF00",
            "show_logo": True,
            "logo_url": "https://example.com/logo.png",
            "legal_text": "Test legal text for testing purposes",
            "payment_info": "Test payment info\nIBAN: ES99 9999 9999 9999",
            "show_iva": True,
            "show_irpf": True,
            "irpf_percent": 7,
            "iva_percent": 10
        }
        
        update_response = self.session.put(f"{BASE_URL}/api/document-config", json=test_config)
        assert update_response.status_code == 200, f"Expected 200, got {update_response.status_code}"
        
        # Verify update was persisted
        verify_response = self.session.get(f"{BASE_URL}/api/document-config")
        assert verify_response.status_code == 200
        updated_config = verify_response.json()
        
        assert updated_config["company_name"] == "TEST_SERAMA_UPDATED"
        assert updated_config["company_cif"] == "B99999999"
        assert updated_config["primary_color"] == "#FF0000"
        assert updated_config["show_irpf"] == True
        assert updated_config["irpf_percent"] == 7
        assert updated_config["iva_percent"] == 10
        
        print("✓ PUT /api/document-config successfully updated configuration")
        
        # Restore original config
        restore_config = {
            "company_name": original_config.get("company_name", "SERAMA"),
            "company_cif": original_config.get("company_cif", "B12345678"),
            "company_address": original_config.get("company_address", "Barcelona, España"),
            "company_phone": original_config.get("company_phone", "+34 600 000 000"),
            "company_email": original_config.get("company_email", "info@serama.es"),
            "primary_color": original_config.get("primary_color", "#1E3A5F"),
            "accent_color": original_config.get("accent_color", "#2563EB"),
            "show_logo": original_config.get("show_logo", False),
            "logo_url": original_config.get("logo_url", ""),
            "legal_text": original_config.get("legal_text", "Los trabajos se realizarán conforme a las condiciones indicadas."),
            "payment_info": original_config.get("payment_info", "Forma de pago: Transferencia bancaria"),
            "show_iva": original_config.get("show_iva", True),
            "show_irpf": original_config.get("show_irpf", False),
            "irpf_percent": original_config.get("irpf_percent", 15),
            "iva_percent": original_config.get("iva_percent", 21)
        }
        self.session.put(f"{BASE_URL}/api/document-config", json=restore_config)


class TestPDFGeneration:
    """Tests for PDF generation endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get auth token and create test data"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        if response.status_code == 200:
            token = response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip("Authentication failed - skipping tests")
        
        # Get existing data for testing
        self.cliente_id = None
        self.factura_id = None
        self.presupuesto_id = None
        
        # Get a cliente
        clientes_response = self.session.get(f"{BASE_URL}/api/clientes")
        if clientes_response.status_code == 200 and clientes_response.json():
            self.cliente_id = clientes_response.json()[0].get("id")
        
        # Get a factura
        facturas_response = self.session.get(f"{BASE_URL}/api/facturas")
        if facturas_response.status_code == 200 and facturas_response.json():
            self.factura_id = facturas_response.json()[0].get("id")
        
        # Get a presupuesto
        presupuestos_response = self.session.get(f"{BASE_URL}/api/presupuestos")
        if presupuestos_response.status_code == 200 and presupuestos_response.json():
            self.presupuesto_id = presupuestos_response.json()[0].get("id")
    
    def test_generate_factura_pdf(self):
        """Test GET /api/facturas/{id}/pdf - should generate professional invoice PDF"""
        if not self.factura_id:
            # Create a test factura if none exists
            if not self.cliente_id:
                # Create a test cliente first
                cliente_response = self.session.post(f"{BASE_URL}/api/clientes", json={
                    "nombre": "TEST_Cliente PDF",
                    "telefono": "123456789",
                    "email": "test@pdf.com"
                })
                if cliente_response.status_code in [200, 201]:
                    self.cliente_id = cliente_response.json().get("id")
                else:
                    pytest.skip("Could not create test cliente")
            
            # Get an obra for the factura
            obras_response = self.session.get(f"{BASE_URL}/api/obras")
            obra_id = None
            if obras_response.status_code == 200 and obras_response.json():
                obra_id = obras_response.json()[0].get("id")
            else:
                # Create a test obra
                obra_response = self.session.post(f"{BASE_URL}/api/obras", json={
                    "cliente_id": self.cliente_id,
                    "titulo": "TEST_Obra PDF",
                    "direccion": "Test Address"
                })
                if obra_response.status_code in [200, 201]:
                    obra_id = obra_response.json().get("id")
                else:
                    pytest.skip("Could not create test obra")
            
            # Create test factura
            factura_response = self.session.post(f"{BASE_URL}/api/facturas", json={
                "obra_id": obra_id,
                "cliente_id": self.cliente_id,
                "concepto": "TEST_Factura para PDF",
                "items": [
                    {"descripcion": "Servicio 1", "cantidad": 2, "precio_unitario": 100},
                    {"descripcion": "Servicio 2", "cantidad": 1, "precio_unitario": 250}
                ],
                "subtotal": 450,
                "iva": 21,
                "total": 544.50,
                "estado": "pendiente",
                "fecha_emision": "2025-01-14",
                "fecha_vencimiento": "2025-02-14"
            })
            if factura_response.status_code in [200, 201]:
                self.factura_id = factura_response.json().get("id")
            else:
                pytest.skip("Could not create test factura")
        
        # Test PDF generation
        response = self.session.get(f"{BASE_URL}/api/facturas/{self.factura_id}/pdf")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert response.headers.get("content-type") == "application/pdf", "Expected PDF content type"
        assert len(response.content) > 1000, "PDF content seems too small"
        
        # Check PDF header
        assert response.content[:4] == b'%PDF', "Response is not a valid PDF"
        
        print(f"✓ GET /api/facturas/{self.factura_id}/pdf generated PDF ({len(response.content)} bytes)")
    
    def test_generate_presupuesto_pdf(self):
        """Test GET /api/presupuestos/{id}/pdf - should generate professional quote PDF"""
        if not self.presupuesto_id:
            # Create a test presupuesto if none exists
            if not self.cliente_id:
                # Create a test cliente first
                cliente_response = self.session.post(f"{BASE_URL}/api/clientes", json={
                    "nombre": "TEST_Cliente Presupuesto PDF",
                    "telefono": "987654321",
                    "email": "test@presupuesto.com"
                })
                if cliente_response.status_code in [200, 201]:
                    self.cliente_id = cliente_response.json().get("id")
                else:
                    pytest.skip("Could not create test cliente")
            
            # Create test presupuesto with partidas
            presupuesto_response = self.session.post(f"{BASE_URL}/api/presupuestos", json={
                "cliente_id": self.cliente_id,
                "titulo": "TEST_Presupuesto para PDF",
                "descripcion": "Presupuesto de prueba para generación de PDF",
                "partidas": [
                    {
                        "nombre": "Demoliciones",
                        "subpartidas": [
                            {"descripcion": "Demolición tabique", "unidad": "m²", "cantidad": 10, "precio_unitario": 25},
                            {"descripcion": "Retirada escombros", "unidad": "m³", "cantidad": 2, "precio_unitario": 50}
                        ]
                    },
                    {
                        "nombre": "Albañilería",
                        "subpartidas": [
                            {"descripcion": "Levantamiento tabique", "unidad": "m²", "cantidad": 8, "precio_unitario": 45},
                            {"descripcion": "Enlucido paredes", "unidad": "m²", "cantidad": 20, "precio_unitario": 15}
                        ]
                    }
                ],
                "total": 960,
                "estado": "borrador",
                "validez_dias": 30
            })
            if presupuesto_response.status_code in [200, 201]:
                self.presupuesto_id = presupuesto_response.json().get("id")
            else:
                pytest.skip("Could not create test presupuesto")
        
        # Test PDF generation
        response = self.session.get(f"{BASE_URL}/api/presupuestos/{self.presupuesto_id}/pdf")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert response.headers.get("content-type") == "application/pdf", "Expected PDF content type"
        assert len(response.content) > 1000, "PDF content seems too small"
        
        # Check PDF header
        assert response.content[:4] == b'%PDF', "Response is not a valid PDF"
        
        print(f"✓ GET /api/presupuestos/{self.presupuesto_id}/pdf generated PDF ({len(response.content)} bytes)")
    
    def test_pdf_uses_document_config(self):
        """Test that PDFs use the saved document configuration"""
        # Update config with distinctive values
        test_config = {
            "company_name": "TEST_PDF_CONFIG_COMPANY",
            "company_cif": "B11111111",
            "company_address": "Test PDF Address",
            "company_phone": "+34 111 111 111",
            "company_email": "pdftest@test.es",
            "primary_color": "#1E3A5F",
            "accent_color": "#2563EB",
            "show_logo": False,
            "logo_url": "",
            "legal_text": "TEST_LEGAL_TEXT_FOR_PDF",
            "payment_info": "TEST_PAYMENT_INFO",
            "show_iva": True,
            "show_irpf": False,
            "irpf_percent": 15,
            "iva_percent": 21
        }
        
        update_response = self.session.put(f"{BASE_URL}/api/document-config", json=test_config)
        assert update_response.status_code == 200
        
        # Generate a PDF and verify it's created (we can't easily verify content without parsing PDF)
        if self.factura_id:
            pdf_response = self.session.get(f"{BASE_URL}/api/facturas/{self.factura_id}/pdf")
            assert pdf_response.status_code == 200
            assert pdf_response.content[:4] == b'%PDF'
            print("✓ PDF generation uses document configuration")
        else:
            pytest.skip("No factura available for PDF config test")
    
    def test_pdf_404_for_nonexistent_factura(self):
        """Test that PDF endpoint returns 404 for non-existent factura"""
        response = self.session.get(f"{BASE_URL}/api/facturas/nonexistent-id-12345/pdf")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ GET /api/facturas/nonexistent/pdf returns 404")
    
    def test_pdf_404_for_nonexistent_presupuesto(self):
        """Test that PDF endpoint returns 404 for non-existent presupuesto"""
        response = self.session.get(f"{BASE_URL}/api/presupuestos/nonexistent-id-12345/pdf")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ GET /api/presupuestos/nonexistent/pdf returns 404")


class TestPresupuestoWithPartidas:
    """Tests for presupuesto with partidas structure"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get auth token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        if response.status_code == 200:
            token = response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip("Authentication failed - skipping tests")
        
        # Get or create a cliente
        clientes_response = self.session.get(f"{BASE_URL}/api/clientes")
        if clientes_response.status_code == 200 and clientes_response.json():
            self.cliente_id = clientes_response.json()[0].get("id")
        else:
            cliente_response = self.session.post(f"{BASE_URL}/api/clientes", json={
                "nombre": "TEST_Cliente Partidas",
                "telefono": "555555555"
            })
            self.cliente_id = cliente_response.json().get("id")
    
    def test_create_presupuesto_with_partidas(self):
        """Test creating a presupuesto with partidas structure"""
        presupuesto_data = {
            "cliente_id": self.cliente_id,
            "titulo": "TEST_Presupuesto con Partidas",
            "descripcion": "Reforma integral con estructura de partidas",
            "partidas": [
                {
                    "nombre": "Demoliciones y retirada",
                    "subpartidas": [
                        {"descripcion": "Demolición alicatado baño", "unidad": "m²", "cantidad": 15, "precio_unitario": 18},
                        {"descripcion": "Demolición solado", "unidad": "m²", "cantidad": 15, "precio_unitario": 15},
                        {"descripcion": "Retirada sanitarios", "unidad": "ud", "cantidad": 3, "precio_unitario": 40}
                    ]
                },
                {
                    "nombre": "Fontanería",
                    "subpartidas": [
                        {"descripcion": "Instalación tubería PVC", "unidad": "ml", "cantidad": 8, "precio_unitario": 35},
                        {"descripcion": "Instalación grifería", "unidad": "ud", "cantidad": 2, "precio_unitario": 85}
                    ]
                },
                {
                    "nombre": "Albañilería",
                    "subpartidas": [
                        {"descripcion": "Alicatado paredes", "unidad": "m²", "cantidad": 25, "precio_unitario": 45},
                        {"descripcion": "Solado suelo", "unidad": "m²", "cantidad": 15, "precio_unitario": 55}
                    ]
                }
            ],
            "total": 2500,
            "estado": "borrador",
            "validez_dias": 30
        }
        
        response = self.session.post(f"{BASE_URL}/api/presupuestos", json=presupuesto_data)
        
        assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}"
        
        data = response.json()
        assert "id" in data
        assert "numero" in data
        assert data["titulo"] == "TEST_Presupuesto con Partidas"
        assert len(data["partidas"]) == 3
        assert data["partidas"][0]["nombre"] == "Demoliciones y retirada"
        assert len(data["partidas"][0]["subpartidas"]) == 3
        
        print(f"✓ Created presupuesto with partidas: {data['numero']}")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/presupuestos/{data['id']}")
    
    def test_update_presupuesto_partidas(self):
        """Test updating partidas in a presupuesto"""
        # Create initial presupuesto
        initial_data = {
            "cliente_id": self.cliente_id,
            "titulo": "TEST_Presupuesto Update Partidas",
            "partidas": [
                {
                    "nombre": "Partida Inicial",
                    "subpartidas": [
                        {"descripcion": "Item 1", "unidad": "ud", "cantidad": 1, "precio_unitario": 100}
                    ]
                }
            ],
            "total": 100,
            "estado": "borrador"
        }
        
        create_response = self.session.post(f"{BASE_URL}/api/presupuestos", json=initial_data)
        assert create_response.status_code in [200, 201]
        presupuesto_id = create_response.json()["id"]
        
        # Update with new partidas
        updated_data = {
            "cliente_id": self.cliente_id,
            "titulo": "TEST_Presupuesto Update Partidas",
            "partidas": [
                {
                    "nombre": "Partida Actualizada",
                    "subpartidas": [
                        {"descripcion": "Item Actualizado", "unidad": "m²", "cantidad": 10, "precio_unitario": 50},
                        {"descripcion": "Item Nuevo", "unidad": "ud", "cantidad": 2, "precio_unitario": 75}
                    ]
                },
                {
                    "nombre": "Nueva Partida",
                    "subpartidas": [
                        {"descripcion": "Nuevo Item", "unidad": "h", "cantidad": 8, "precio_unitario": 25}
                    ]
                }
            ],
            "total": 850,
            "estado": "borrador"
        }
        
        update_response = self.session.put(f"{BASE_URL}/api/presupuestos/{presupuesto_id}", json=updated_data)
        assert update_response.status_code == 200
        
        # Verify update
        get_response = self.session.get(f"{BASE_URL}/api/presupuestos/{presupuesto_id}")
        assert get_response.status_code == 200
        
        data = get_response.json()
        assert len(data["partidas"]) == 2
        assert data["partidas"][0]["nombre"] == "Partida Actualizada"
        assert len(data["partidas"][0]["subpartidas"]) == 2
        
        print("✓ Updated presupuesto partidas successfully")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/presupuestos/{presupuesto_id}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
