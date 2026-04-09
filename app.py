import sys, os, traceback
sys.path.insert(0, os.path.dirname(__file__))
from flask import Flask, render_template, request, jsonify, redirect, url_for
import db

app = Flask(__name__, template_folder='frontend/templates', static_folder='frontend/static')
db.init_db()

@app.route('/')
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', data=db.get_dashboard_data(), config=db.get_config())

@app.route('/presupuesto')
def presupuesto():
    return render_template('presupuesto.html',
        registros=db.get_presupuesto(), proveedores=db.get_proveedores(),
        categorias=db.get_categorias(), config=db.get_config())

@app.route('/proveedores')
def proveedores():
    return render_template('proveedores.html',
        proveedores=db.get_proveedores(), categorias=db.get_categorias(), config=db.get_config())

@app.route('/admin')
def admin():
    return render_template('admin.html',
        registros=db.get_presupuesto(), proveedores=db.get_proveedores(),
        categorias=db.get_categorias(), config=db.get_config())

# ── API ───────────────────────────────────────────────────────────────────────
def safe_json(fn, *args, **kwargs):
    try:
        result = fn(*args, **kwargs)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/categorias')
def api_categorias():
    return jsonify(db.get_categorias())

@app.route('/api/proveedores')
def api_proveedores():
    return jsonify(db.get_proveedores())

@app.route('/api/proveedor/add', methods=['POST'])
def api_add_proveedor():
    try:
        new_id = db.add_proveedor(request.get_json())
        return jsonify({"success": True, "id": new_id})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/proveedor/update', methods=['POST'])
def api_update_proveedor():
    try:
        data = request.get_json()
        db.update_proveedor(data.pop('id'), data)
        return jsonify({"success": True})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/proveedor/delete', methods=['POST'])
def api_delete_proveedor():
    try:
        db.delete_proveedor(request.get_json().get('id'))
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/registro/add', methods=['POST'])
def api_add_registro():
    try:
        new_id = db.add_registro(request.get_json())
        return jsonify({"success": True, "id": new_id})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/registro/update', methods=['POST'])
def api_update_registro():
    try:
        data = request.get_json()
        db.update_registro(data.pop('id'), data)
        return jsonify({"success": True})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/registro/delete', methods=['POST'])
def api_delete_registro():
    try:
        db.delete_registro(request.get_json().get('id'))
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/abono/add', methods=['POST'])
def api_add_abono():
    try:
        db.add_abono(request.get_json())
        return jsonify({"success": True})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/config/get')
def api_get_config():
    return jsonify(db.get_config())

@app.route('/api/config/update', methods=['POST'])
def api_update_config():
    try:
        db.update_config(request.get_json())
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/dashboard')
def api_dashboard():
    return jsonify(db.get_dashboard_data())

@app.route('/api/presupuesto')
def api_presupuesto():
    return jsonify(db.get_presupuesto())

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
