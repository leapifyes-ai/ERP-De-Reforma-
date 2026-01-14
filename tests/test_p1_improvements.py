"""
Test P1 Improvements for ERP SERAMA:
1. Calculadora ROI - 6 tipos de trabajo con iconos
2. Calculadora ROI - Cálculo de ROI, margen, beneficio neto
3. Calculadora ROI - Métricas adicionales (Precio/m², Beneficio/Hora, Beneficio/Día)
4. Calculadora ROI - Recomendaciones automáticas según margen
5. Duplicar presupuesto - POST /api/presupuestos/{id}/duplicar
6. Duplicar factura - POST /api/facturas/{id}/duplicar
7. Exportar presupuestos con filtro de estado
8. Exportar facturas con filtro de fechas
9. Exportar obras con filtro de cliente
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
        return response.json().get("access_token")
    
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


class TestDuplicarPresupuesto:
    """Test duplicar presupuesto endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json().get("access_token")
        return {"Authorization": f"Bearer {token}"}
    
    def test_duplicar_presupuesto_success(self, auth_headers):
        """Test duplicating an existing presupuesto"""
        # First get list of presupuestos
        response = requests.get(f"{BASE_URL}/api/presupuestos", headers=auth_headers)
        assert response.status_code == 200
        presupuestos = response.json()
        
        if len(presupuestos) == 0:
            pytest.skip("No presupuestos available to duplicate")
        
        original = presupuestos[0]
        original_id = original["id"]
        original_numero = original.get("numero", "")
        
        # Duplicate the presupuesto
        response = requests.post(f"{BASE_URL}/api/presupuestos/{original_id}/duplicar", headers=auth_headers)
        assert response.status_code == 200, f"Duplicar failed: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert "numero" in data
        assert data["id"] != original_id, "Duplicated presupuesto should have new ID"
        assert data["numero"] != original_numero, "Duplicated presupuesto should have new numero"
        assert "PRE-" in data["numero"], "Numero should have PRE- prefix"
        
        # Verify the duplicated presupuesto exists and has estado 'borrador'
        response = requests.get(f"{BASE_URL}/api/presupuestos/{data['id']}", headers=auth_headers)
        assert response.status_code == 200
        duplicado = response.json()
        assert duplicado["estado"] == "borrador", "Duplicated presupuesto should have estado 'borrador'"
        assert duplicado["titulo"] == original["titulo"], "Duplicated presupuesto should have same titulo"
        
        # Cleanup - delete the duplicated presupuesto
        requests.delete(f"{BASE_URL}/api/presupuestos/{data['id']}", headers=auth_headers)
    
    def test_duplicar_presupuesto_not_found(self, auth_headers):
        """Test duplicating non-existent presupuesto"""
        response = requests.post(f"{BASE_URL}/api/presupuestos/non-existent-id/duplicar", headers=auth_headers)
        assert response.status_code == 404


class TestDuplicarFactura:
    """Test duplicar factura endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json().get("access_token")
        return {"Authorization": f"Bearer {token}"}
    
    def test_duplicar_factura_success(self, auth_headers):
        """Test duplicating an existing factura"""
        # First get list of facturas
        response = requests.get(f"{BASE_URL}/api/facturas", headers=auth_headers)
        assert response.status_code == 200
        facturas = response.json()
        
        if len(facturas) == 0:
            pytest.skip("No facturas available to duplicate")
        
        original = facturas[0]
        original_id = original["id"]
        original_numero = original.get("numero", "")
        
        # Duplicate the factura
        response = requests.post(f"{BASE_URL}/api/facturas/{original_id}/duplicar", headers=auth_headers)
        assert response.status_code == 200, f"Duplicar failed: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert "numero" in data
        assert data["id"] != original_id, "Duplicated factura should have new ID"
        assert data["numero"] != original_numero, "Duplicated factura should have new numero"
        assert "FAC-" in data["numero"], "Numero should have FAC- prefix"
        
        # Verify the duplicated factura exists and has estado 'borrador'
        response = requests.get(f"{BASE_URL}/api/facturas/{data['id']}", headers=auth_headers)
        assert response.status_code == 200
        duplicado = response.json()
        assert duplicado["estado"] == "borrador", "Duplicated factura should have estado 'borrador'"
        assert duplicado["concepto"] == original["concepto"], "Duplicated factura should have same concepto"
        
        # Cleanup - delete the duplicated factura
        requests.delete(f"{BASE_URL}/api/facturas/{data['id']}", headers=auth_headers)
    
    def test_duplicar_factura_not_found(self, auth_headers):
        """Test duplicating non-existent factura"""
        response = requests.post(f"{BASE_URL}/api/facturas/non-existent-id/duplicar", headers=auth_headers)
        assert response.status_code == 404


class TestExportWithFilters:
    """Test export endpoints with filters"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json().get("access_token")
        return {"Authorization": f"Bearer {token}"}
    
    def test_export_presupuestos_no_filter(self, auth_headers):
        """Test export presupuestos without filters"""
        response = requests.get(f"{BASE_URL}/api/export/presupuestos", headers=auth_headers)
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_presupuestos_with_estado_filter(self, auth_headers):
        """Test export presupuestos with estado filter"""
        response = requests.get(f"{BASE_URL}/api/export/presupuestos?estado=borrador", headers=auth_headers)
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_presupuestos_with_date_filter(self, auth_headers):
        """Test export presupuestos with date filters"""
        response = requests.get(
            f"{BASE_URL}/api/export/presupuestos?fecha_desde=2024-01-01&fecha_hasta=2025-12-31", 
            headers=auth_headers
        )
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_facturas_no_filter(self, auth_headers):
        """Test export facturas without filters"""
        response = requests.get(f"{BASE_URL}/api/export/facturas", headers=auth_headers)
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_facturas_with_date_filter(self, auth_headers):
        """Test export facturas with date filters"""
        response = requests.get(
            f"{BASE_URL}/api/export/facturas?fecha_desde=2024-01-01&fecha_hasta=2025-12-31", 
            headers=auth_headers
        )
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_facturas_with_estado_filter(self, auth_headers):
        """Test export facturas with estado filter"""
        response = requests.get(f"{BASE_URL}/api/export/facturas?estado=pendiente", headers=auth_headers)
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_obras_no_filter(self, auth_headers):
        """Test export obras without filters"""
        response = requests.get(f"{BASE_URL}/api/export/obras", headers=auth_headers)
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_obras_with_cliente_filter(self, auth_headers):
        """Test export obras with cliente_id filter"""
        # First get a cliente_id
        response = requests.get(f"{BASE_URL}/api/clientes", headers=auth_headers)
        clientes = response.json()
        
        if len(clientes) > 0:
            cliente_id = clientes[0]["id"]
            response = requests.get(f"{BASE_URL}/api/export/obras?cliente_id={cliente_id}", headers=auth_headers)
            assert response.status_code == 200
            assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")
    
    def test_export_obras_with_estado_filter(self, auth_headers):
        """Test export obras with estado filter"""
        response = requests.get(f"{BASE_URL}/api/export/obras?estado=en_curso", headers=auth_headers)
        assert response.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("content-type", "")


class TestCalculadoraROI:
    """Test Calculadora ROI backend endpoint"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@serama.es",
            "password": "test123"
        })
        token = response.json().get("access_token")
        return {"Authorization": f"Bearer {token}"}
    
    def test_calculadora_roi_reforma_integral(self, auth_headers):
        """Test ROI calculation for reforma integral"""
        payload = {
            "tipo_trabajo": "reforma_integral",
            "metros_cuadrados": 50,
            "coste_materiales": 5000,
            "horas_mano_obra": 100,
            "coste_hora": 25,
            "otros_gastos": 500,
            "precio_cliente": 0,  # Let it calculate
            "margen_deseado": 35
        }
        response = requests.post(f"{BASE_URL}/api/calculadora/roi", json=payload, headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        
        # Verify resumen fields
        assert "resumen" in data
        assert "coste_total" in data["resumen"]
        assert "precio_sugerido" in data["resumen"]
        assert "beneficio_bruto" in data["resumen"]
        assert "margen_porcentaje" in data["resumen"]
        assert "roi_porcentaje" in data["resumen"]
        
        # Verify desglose_costes
        assert "desglose_costes" in data
        assert data["desglose_costes"]["materiales"] == 5000
        assert data["desglose_costes"]["mano_obra"] == 2500  # 100h * 25€
        assert data["desglose_costes"]["otros"] == 500
        
        # Verify metricas_avanzadas
        assert "metricas_avanzadas" in data
        assert "precio_m2" in data["metricas_avanzadas"]
        assert "coste_m2" in data["metricas_avanzadas"]
        assert "beneficio_por_hora" in data["metricas_avanzadas"]
        
        # Verify comparacion_mercado
        assert "comparacion_mercado" in data
        assert data["comparacion_mercado"]["tipo_trabajo"] == "reforma_integral"
        
        # Verify recomendaciones
        assert "recomendaciones" in data
        assert isinstance(data["recomendaciones"], list)
    
    def test_calculadora_roi_with_fixed_price(self, auth_headers):
        """Test ROI calculation with fixed client price"""
        payload = {
            "tipo_trabajo": "pintura",
            "metros_cuadrados": 100,
            "coste_materiales": 500,
            "horas_mano_obra": 20,
            "coste_hora": 25,
            "otros_gastos": 0,
            "precio_cliente": 2000,  # Fixed price
            "margen_deseado": 35
        }
        response = requests.post(f"{BASE_URL}/api/calculadora/roi", json=payload, headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        
        # Verify it uses the fixed price
        assert data["resumen"]["precio_sugerido"] == 2000
        
        # Coste total = 500 + (20*25) + 0 = 1000
        assert data["resumen"]["coste_total"] == 1000
        
        # Beneficio = 2000 - 1000 = 1000
        assert data["resumen"]["beneficio_bruto"] == 1000
        
        # Margen = 1000/2000 * 100 = 50%
        assert data["resumen"]["margen_porcentaje"] == 50.0
    
    def test_precios_referencia_endpoint(self, auth_headers):
        """Test precios referencia endpoint"""
        response = requests.get(f"{BASE_URL}/api/calculadora/precios-referencia", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "tipos_trabajo" in data
        assert "costes_hora_referencia" in data
        
        # Verify tipos_trabajo has expected types
        tipos = [t["id"] for t in data["tipos_trabajo"]]
        assert "reforma_bano" in tipos
        assert "reforma_cocina" in tipos
        assert "reforma_integral" in tipos
        assert "pintura" in tipos
        assert "fachada" in tipos


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
