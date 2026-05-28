import subprocess
import json
import time
import uuid

BASE_URL = "http://localhost:8000"

results_md = ["# Control de Pruebas de Endpoints (Rutas Buenas y Malas)\n"]
results_md.append("| Endpoint | Método | Escenario | Esperado | Recibido | Resultado | Comando Curl |")
results_md.append("|----------|--------|-----------|----------|----------|-----------|--------------|")

responses_md = ["\n## Respuestas JSON Detalladas\n"]

def run_test(scenario, method, endpoint, expected_status, payload=None):
    url = f"{BASE_URL}{endpoint}"
    # Agregamos -w "\n%{http_code}" para capturar verdaderamente el estado HTTP de curl
    cmd = ['curl', '-s', '-w', '\n%{http_code}', '-X', method, url, '-H', 'accept: application/json']
    
    if payload is not None:
        cmd.extend(['-H', 'Content-Type: application/json', '-d', json.dumps(payload)])
        
    print(f"Running [{scenario}]: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    output_lines = result.stdout.strip().split('\n')
    try:
        http_code = int(output_lines[-1])
        body_str = '\n'.join(output_lines[:-1])
    except ValueError:
        http_code = 500
        body_str = result.stdout
        
    try:
        resp = json.loads(body_str) if body_str else {}
    except json.JSONDecodeError:
        resp = {"raw": body_str}
        
    # Verificar si pasó
    if isinstance(expected_status, list):
        success = http_code in expected_status
    else:
        success = (http_code == expected_status)
        
    icon = "✅ Pasa" if success else "❌ Falla"
    
    # Formateo para markdown sin el -w oculto
    cmd_str = ' '.join(cmd).replace('-w \n%{http_code} ', '')
    exp_str = str(expected_status)
    
    results_md.append(f"| `{endpoint}` | {method} | {scenario} | {exp_str} | {http_code} | {icon} | `{cmd_str}` |")
    responses_md.append(f"### {scenario} ({method} {endpoint})\n**Status HTTP Esperado:** {exp_str} | **Recibido:** {http_code}\n```json\n{json.dumps(resp, indent=2, ensure_ascii=False)}\n```\n")
    
    return http_code, resp

# ================= RUTAS =================
print("\n--- Testing Root ---")
run_test("Raíz de API correcta", "GET", "/", [200, 201])

# ================= USUARIOS =================
print("\n--- Testing Users ---")
user_ts = int(time.time())
valid_user_payload = {
    "first_name": "Juan",
    "last_name": "Perez",
    "username": f"juan_{user_ts}",
    "email": f"juan_{user_ts}@test.com",
    "password": "Password123"
}

# Malas Prácticas (POST)
run_test("Crear usuario sin password (Bad Req)", "POST", "/api/v1/users", [400, 422], {"first_name": "Fallo", "username": f"fallo_{user_ts}"})
bad_pwd = valid_user_payload.copy()
bad_pwd["password"] = "123"
run_test("Crear usuario password corta (Bad Req)", "POST", "/api/v1/users", [400, 422], bad_pwd)

# Buenas (POST)
status, resp = run_test("Crear usuario válido (Ok)", "POST", "/api/v1/users", [200, 201], valid_user_payload)
user_id = resp.get("resultado", {}).get("id") if isinstance(resp.get("resultado"), dict) else resp.get("resultado")
if not user_id:
    user_id = str(uuid.uuid4())

# Mala Práctica (POST) - Duplicado
run_test("Crear usuario duplicado (Conflict/Bad)", "POST", "/api/v1/users", [400, 409], valid_user_payload)

# (GET)
run_test("Listar todos los usuarios (Ok)", "GET", "/api/v1/users", 200)

fake_uuid = str(uuid.uuid4())
run_test("Obtener usuario ID inválido (Bad Req)", "GET", "/api/v1/users/esto-no-es-uuid", [400, 422])
run_test("Obtener usuario no extistente (Not Found)", "GET", f"/api/v1/users/{fake_uuid}", 404)
run_test("Obtener usuario correcto (Ok)", "GET", f"/api/v1/users/{user_id}", 200)

# (PUT)
run_test("Actualizar PUT faltando campos (Bad Req)", "PUT", f"/api/v1/users/{user_id}", [400, 422], {"first_name": "SoloNombre"})
put_payload = valid_user_payload.copy()
put_payload["first_name"] = "Juan Modificado"
run_test("Actualizar PUT completo (Ok)", "PUT", f"/api/v1/users/{user_id}", 200, put_payload)

# (PATCH)
run_test("Actualizar PATCH email inválido (Bad Req)", "PATCH", f"/api/v1/users/{user_id}", [400, 422], {"email": "no-es-correo"})
run_test("Actualizar PATCH correcto (Ok)", "PATCH", f"/api/v1/users/{user_id}", 200, {"last_name": "Perez Patch"})

# Resto de validaciones
run_test("Desactivar usuario (Ok)", "PATCH", f"/api/v1/users/{user_id}/deactivate", 200)
run_test("Activar usuario (Ok)", "PATCH", f"/api/v1/users/{user_id}/activate", 200)

run_test("Cambio password mal match (Bad Req)", "POST", f"/api/v1/users/{user_id}/change-password", [400, 422], {"current_password": "Password123", "new_password": "NewPwd1", "confirm_password": "NewPwd2"})
run_test("Cambio password correcto (Ok)", "POST", f"/api/v1/users/{user_id}/change-password", 200, {"current_password": "Password123", "new_password": "NewPassword123", "confirm_password": "NewPassword123"})

run_test("Eliminar usuario existente (Ok)", "DELETE", f"/api/v1/users/{user_id}", 200)
run_test("Eliminar usuario inexistente (Not Found)", "DELETE", f"/api/v1/users/{fake_uuid}", 404)
run_test("Restaurar usuario correcto (Ok)", "PATCH", f"/api/v1/users/{user_id}/restore", 200)


# ================= PRODUCTOS =================
print("\n--- Testing Products ---")
prod_ts = int(time.time())
valid_prod_payload = {
    "name": f"Prod_{prod_ts}",
    "type": "Gadget",
    "price": 99.99
}

# (POST) Malo y Bueno
bad_prod_payload = valid_prod_payload.copy()
bad_prod_payload["price"] = -10
run_test("Crear prod precio negativo (Bad Req)", "POST", "/api/v1/products", [400, 422], bad_prod_payload)

status, resp = run_test("Crear prod valido (Ok)", "POST", "/api/v1/products", [200, 201], valid_prod_payload)
prod_id = resp.get("resultado", {}).get("id") if isinstance(resp.get("resultado"), dict) else resp.get("resultado")
if not prod_id:
    prod_id = str(uuid.uuid4())

# (GET)
run_test("Listar todos prod (Ok)", "GET", "/api/v1/products", 200)
run_test("Obtener prod correcto (Ok)", "GET", f"/api/v1/products/{prod_id}", 200)
run_test("Obtener prod no existente (Not Found)", "GET", f"/api/v1/products/{fake_uuid}", 404)

# (PUT / PATCH)
put_prod_payload = valid_prod_payload.copy()
put_prod_payload["price"] = 120.00
run_test("Actualizar PUT prod (Ok)", "PUT", f"/api/v1/products/{prod_id}", 200, put_prod_payload)

run_test("Actualizar PATCH prod precio int (Ok)", "PATCH", f"/api/v1/products/{prod_id}", 200, {"price": 100})
run_test("Actualizar PATCH prod precio -1 (Bad Req)", "PATCH", f"/api/v1/products/{prod_id}", [400, 422], {"price": -5})

# Resto de endpoints 
run_test("Desactivar prod (Ok)", "PATCH", f"/api/v1/products/{prod_id}/deactivate", 200)
run_test("Activar prod (Ok)", "PATCH", f"/api/v1/products/{prod_id}/activate", 200)
run_test("Eliminar prod (Ok)", "DELETE", f"/api/v1/products/{prod_id}", 200)
run_test("Restaurar prod (Ok)", "PATCH", f"/api/v1/products/{prod_id}/restore", 200)


# Guardar a archivo
with open('STATUS_ENDPOINTS.md', 'w') as f:
    f.write("\n".join(results_md))
    f.write("\n\n" + "\n".join(responses_md))

print("\nSe ha guardado el estado de los caminos buenos y malos en STATUS_ENDPOINTS.md")
