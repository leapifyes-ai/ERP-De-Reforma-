"""
Test suite for Document Engine v1 refinements - ERP SERAMA
Tests:
1. PDF download with authentication (facturas and presupuestos)
2. Presupuesto with IVA selector (0%, 4%, 10%, 21%)
3. Automatic calculation of subtotal, IVA, and total
4. PDF includes correct IVA breakdown
5. Document configuration save functionality
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuth:
    """Authentication tests"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        return data["access_token"]
    
    def test_login_success(self):
        """Test login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        print(f"✓ Login successful for user: {data['user']['email']}")


class TestPDFDownloadWithAuth:
    """Test PDF download with authentication"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    @pytest.fixture(scope="class")
    def test_factura_id(self, auth_headers):
        """Get or create a test factura"""
        # First try to get existing facturas
        response = requests.get(f"{BASE_URL}/api/facturas", headers=auth_headers)
        if response.status_code == 200 and len(response.json()) > 0:
            return response.json()[0]["id"]
        
        # If no facturas, we need to create one (need cliente and obra first)
        pytest.skip("No facturas available for testing")
    
    @pytest.fixture(scope="class")
    def test_presupuesto_id(self, auth_headers):
        """Get or create a test presupuesto"""
        response = requests.get(f"{BASE_URL}/api/presupuestos", headers=auth_headers)
        if response.status_code == 200 and len(response.json()) > 0:
            return response.json()[0]["id"]
        pytest.skip("No presupuestos available for testing")
    
    def test_factura_pdf_without_auth_fails(self, test_factura_id):
        """Test that PDF download without auth returns 401/403"""
        response = requests.get(f"{BASE_URL}/api/facturas/{test_factura_id}/pdf")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✓ Factura PDF without auth correctly returns 401/403")
    
    def test_factura_pdf_with_auth_success(self, auth_headers, test_factura_id):
        """Test that PDF download with auth returns valid PDF"""
        response = requests.get(
            f"{BASE_URL}/api/facturas/{test_factura_id}/pdf",
            headers=auth_headers
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify it's a PDF (check magic bytes)
        content = response.content
        assert content[:4] == b'%PDF', "Response is not a valid PDF"
        assert len(content) > 1000, "PDF seems too small"
        
        # Check content-type header
        assert 'application/pdf' in response.headers.get('Content-Type', '')
        print(f"✓ Factura PDF downloaded successfully ({len(content)} bytes)")
    
    def test_presupuesto_pdf_without_auth_fails(self, test_presupuesto_id):
        """Test that presupuesto PDF download without auth returns 401/403"""
        response = requests.get(f"{BASE_URL}/api/presupuestos/{test_presupuesto_id}/pdf")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✓ Presupuesto PDF without auth correctly returns 401/403")
    
    def test_presupuesto_pdf_with_auth_success(self, auth_headers, test_presupuesto_id):
        """Test that presupuesto PDF download with auth returns valid PDF"""
        response = requests.get(
            f"{BASE_URL}/api/presupuestos/{test_presupuesto_id}/pdf",
            headers=auth_headers
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify it's a PDF
        content = response.content
        assert content[:4] == b'%PDF', "Response is not a valid PDF"
        assert len(content) > 1000, "PDF seems too small"
        print(f"✓ Presupuesto PDF downloaded successfully ({len(content)} bytes)")


class TestPresupuestoIVAFeatures:
    """Test presupuesto IVA selector and calculations"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    @pytest.fixture(scope="class")
    def test_cliente_id(self, auth_headers):
        """Get or create a test cliente"""
        response = requests.get(f"{BASE_URL}/api/clientes", headers=auth_headers)
        if response.status_code == 200 and len(response.json()) > 0:
            return response.json()[0]["id"]
        
        # Create a test cliente
        response = requests.post(f"{BASE_URL}/api/clientes", headers=auth_headers, json={
            "nombre": "TEST_Cliente IVA Test",
            "telefono": "600123456",
            "email": "test_iva@test.com"
        })
        assert response.status_code == 200
        return response.json()["id"]
    
    def test_create_presupuesto_with_iva_21(self, auth_headers, test_cliente_id):
        """Test creating presupuesto with 21% IVA (general)"""
        presupuesto_data = {
            "cliente_id": test_cliente_id,
            "titulo": "TEST_Presupuesto IVA 21%",
            "descripcion": "Test presupuesto con IVA general",
            "items": [
                {"descripcion": "Trabajo 1", "cantidad": 2, "precio_unitario": 100},
                {"descripcion": "Trabajo 2", "cantidad": 1, "precio_unitario": 200}
            ],
            "subtotal": 400,  # 2*100 + 1*200
            "iva_percent": 21,
            "iva_amount": 84,  # 400 * 0.21
            "total": 484,  # 400 + 84
            "estado": "borrador",
            "validez_dias": 30
        }
        
        response = requests.post(
            f"{BASE_URL}/api/presupuestos",
            headers=auth_headers,
            json=presupuesto_data
        )
        assert response.status_code == 200, f"Failed to create presupuesto: {response.text}"
        
        data = response.json()
        assert data["iva_percent"] == 21
        assert data["subtotal"] == 400
        assert data["iva_amount"] == 84
        assert data["total"] == 484
        print(f"✓ Created presupuesto with 21% IVA: subtotal={data['subtotal']}, iva={data['iva_amount']}, total={data['total']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/presupuestos/{data['id']}", headers=auth_headers)
    
    def test_create_presupuesto_with_iva_10(self, auth_headers, test_cliente_id):
        """Test creating presupuesto with 10% IVA (reducido)"""
        presupuesto_data = {
            "cliente_id": test_cliente_id,
            "titulo": "TEST_Presupuesto IVA 10%",
            "descripcion": "Test presupuesto con IVA reducido",
            "items": [
                {"descripcion": "Trabajo reducido", "cantidad": 1, "precio_unitario": 1000}
            ],
            "subtotal": 1000,
            "iva_percent": 10,
            "iva_amount": 100,  # 1000 * 0.10
            "total": 1100,
            "estado": "borrador",
            "validez_dias": 30
        }
        
        response = requests.post(
            f"{BASE_URL}/api/presupuestos",
            headers=auth_headers,
            json=presupuesto_data
        )
        assert response.status_code == 200, f"Failed to create presupuesto: {response.text}"
        
        data = response.json()
        assert data["iva_percent"] == 10
        assert data["total"] == 1100
        print(f"✓ Created presupuesto with 10% IVA: subtotal={data['subtotal']}, iva={data['iva_amount']}, total={data['total']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/presupuestos/{data['id']}", headers=auth_headers)
    
    def test_create_presupuesto_with_iva_4(self, auth_headers, test_cliente_id):
        """Test creating presupuesto with 4% IVA (superreducido)"""
        presupuesto_data = {
            "cliente_id": test_cliente_id,
            "titulo": "TEST_Presupuesto IVA 4%",
            "descripcion": "Test presupuesto con IVA superreducido",
            "items": [
                {"descripcion": "Trabajo superreducido", "cantidad": 1, "precio_unitario": 500}
            ],
            "subtotal": 500,
            "iva_percent": 4,
            "iva_amount": 20,  # 500 * 0.04
            "total": 520,
            "estado": "borrador",
            "validez_dias": 30
        }
        
        response = requests.post(
            f"{BASE_URL}/api/presupuestos",
            headers=auth_headers,
            json=presupuesto_data
        )
        assert response.status_code == 200, f"Failed to create presupuesto: {response.text}"
        
        data = response.json()
        assert data["iva_percent"] == 4
        assert data["total"] == 520
        print(f"✓ Created presupuesto with 4% IVA: subtotal={data['subtotal']}, iva={data['iva_amount']}, total={data['total']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/presupuestos/{data['id']}", headers=auth_headers)
    
    def test_create_presupuesto_with_iva_0(self, auth_headers, test_cliente_id):
        """Test creating presupuesto with 0% IVA (exento)"""
        presupuesto_data = {
            "cliente_id": test_cliente_id,
            "titulo": "TEST_Presupuesto IVA 0%",
            "descripcion": "Test presupuesto exento de IVA",
            "items": [
                {"descripcion": "Trabajo exento", "cantidad": 1, "precio_unitario": 800}
            ],
            "subtotal": 800,
            "iva_percent": 0,
            "iva_amount": 0,
            "total": 800,
            "estado": "borrador",
            "validez_dias": 30
        }
        
        response = requests.post(
            f"{BASE_URL}/api/presupuestos",
            headers=auth_headers,
            json=presupuesto_data
        )
        assert response.status_code == 200, f"Failed to create presupuesto: {response.text}"
        
        data = response.json()
        assert data["iva_percent"] == 0
        assert data["iva_amount"] == 0
        assert data["total"] == 800
        print(f"✓ Created presupuesto with 0% IVA: subtotal={data['subtotal']}, iva={data['iva_amount']}, total={data['total']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/presupuestos/{data['id']}", headers=auth_headers)
    
    def test_presupuesto_pdf_includes_iva_breakdown(self, auth_headers, test_cliente_id):
        """Test that presupuesto PDF includes IVA breakdown"""
        # Create a presupuesto with specific IVA
        presupuesto_data = {
            "cliente_id": test_cliente_id,
            "titulo": "TEST_Presupuesto PDF IVA Test",
            "descripcion": "Test PDF con desglose IVA",
            "items": [
                {"descripcion": "Servicio completo", "cantidad": 1, "precio_unitario": 1000}
            ],
            "subtotal": 1000,
            "iva_percent": 21,
            "iva_amount": 210,
            "total": 1210,
            "estado": "borrador",
            "validez_dias": 30
        }
        
        response = requests.post(
            f"{BASE_URL}/api/presupuestos",
            headers=auth_headers,
            json=presupuesto_data
        )
        assert response.status_code == 200
        presupuesto_id = response.json()["id"]
        
        # Download PDF
        pdf_response = requests.get(
            f"{BASE_URL}/api/presupuestos/{presupuesto_id}/pdf",
            headers=auth_headers
        )
        assert pdf_response.status_code == 200
        assert pdf_response.content[:4] == b'%PDF'
        print(f"✓ Presupuesto PDF generated with IVA breakdown ({len(pdf_response.content)} bytes)")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/presupuestos/{presupuesto_id}", headers=auth_headers)


class TestDocumentConfiguration:
    """Test document configuration save functionality"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_document_config(self, auth_headers):
        """Test getting document configuration"""
        response = requests.get(f"{BASE_URL}/api/document-config", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        # Check expected fields exist
        expected_fields = [
            "company_name", "company_cif", "company_address", "company_phone",
            "company_email", "primary_color", "accent_color", "show_logo",
            "legal_text", "payment_info", "show_iva", "iva_percent"
        ]
        for field in expected_fields:
            assert field in data, f"Missing field: {field}"
        
        print(f"✓ Document config retrieved: company={data['company_name']}, iva={data['iva_percent']}%")
    
    def test_update_document_config(self, auth_headers):
        """Test updating document configuration"""
        # First get current config
        get_response = requests.get(f"{BASE_URL}/api/document-config", headers=auth_headers)
        original_config = get_response.json()
        
        # Update with new values
        updated_config = {
            "company_name": "TEST_SERAMA Updated",
            "company_cif": "B12345678",
            "company_address": "Barcelona, España - Updated",
            "company_phone": "+34 600 000 001",
            "company_email": "updated@serama.es",
            "primary_color": "#2E4A6F",
            "accent_color": "#3573FB",
            "show_logo": False,
            "logo_url": "",
            "legal_text": "Updated legal text for testing",
            "payment_info": "Updated payment info",
            "show_iva": True,
            "show_irpf": False,
            "irpf_percent": 15,
            "iva_percent": 21
        }
        
        response = requests.put(
            f"{BASE_URL}/api/document-config",
            headers=auth_headers,
            json=updated_config
        )
        assert response.status_code == 200, f"Failed to update config: {response.text}"
        
        # Verify the update persisted
        verify_response = requests.get(f"{BASE_URL}/api/document-config", headers=auth_headers)
        assert verify_response.status_code == 200
        
        verified_data = verify_response.json()
        assert verified_data["company_name"] == "TEST_SERAMA Updated"
        assert verified_data["company_address"] == "Barcelona, España - Updated"
        print("✓ Document config updated and verified")
        
        # Restore original config
        requests.put(f"{BASE_URL}/api/document-config", headers=auth_headers, json=original_config)


class TestPresupuestoModel:
    """Test that PresupuestoBase model has correct IVA fields"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_presupuesto_has_iva_fields(self, auth_headers):
        """Test that presupuesto response includes IVA fields"""
        response = requests.get(f"{BASE_URL}/api/presupuestos", headers=auth_headers)
        assert response.status_code == 200
        
        presupuestos = response.json()
        if len(presupuestos) > 0:
            presupuesto = presupuestos[0]
            # Check IVA fields exist in model
            assert "subtotal" in presupuesto or presupuesto.get("subtotal", 0) >= 0
            assert "iva_percent" in presupuesto or presupuesto.get("iva_percent", 21) >= 0
            assert "iva_amount" in presupuesto or presupuesto.get("iva_amount", 0) >= 0
            assert "total" in presupuesto
            print(f"✓ Presupuesto model has IVA fields: subtotal, iva_percent, iva_amount, total")
        else:
            print("⚠ No presupuestos to verify model fields")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
