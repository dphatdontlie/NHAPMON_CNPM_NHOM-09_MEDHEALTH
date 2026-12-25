import sqlite3
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.exceptions import HTTPException

from .config import load_config
from .errors import APIError
from .migrations import database_needs_upgrade


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(load_config(app.instance_path))
    if test_config:
        app.config.update(test_config)
    app.config['DATABASE'] = str(Path(app.config['DATABASE']).expanduser().resolve())

    from . import admin, appointments, auth, catalog, clinical, commands, db, directory, inbox, preferences, profiles, records, reports, schedule

    db.init_app(app)
    commands.init_app(app)
    for blueprint in (auth.auth_bp, directory.directory_bp, appointments.appointments_bp, clinical.clinical_bp, schedule.schedule_bp, catalog.catalog_bp, profiles.profiles_bp, records.records_bp, preferences.preferences_bp, inbox.inbox_bp, admin.admin_bp, reports.reports_bp):
        app.register_blueprint(blueprint)

    @app.get('/', defaults={'surface': 'web'})
    @app.get('/mobile', defaults={'surface': 'mobile'})
    @app.get('/desktop', defaults={'surface': 'desktop'})
    def index(surface):
        return render_template('index.html', surface=surface)

    @app.get('/medhealth-sw.js')
    def service_worker():
        return send_from_directory(app.static_folder, 'sw.js', max_age=0)

    @app.get('/api/v1/health')
    def health():
        path = app.config['DATABASE']
        initialized = db.database_is_initialized(path)
        return jsonify(data={
            'status': 'ok',
            'stage': 'medhealth-demo',
            'database_initialized': initialized,
            'database_upgrade_required': initialized and database_needs_upgrade(path),
        })

    @app.errorhandler(APIError)
    def api_error(error):
        return jsonify(error={
            'code': error.code, 'message': error.message, 'fields': error.fields,
        }), error.status

    @app.errorhandler(HTTPException)
    def http_error(error):
        if not request.path.startswith('/api/'):
            return error
        response = error.get_response()
        response.data = app.json.dumps({'error': {
            'code': error.name.upper().replace(' ', '_'),
            'message': error.description, 'fields': {},
        }})
        response.content_type = 'application/json'
        return response

    @app.errorhandler(sqlite3.OperationalError)
    def database_error(error):
        code = getattr(error, 'sqlite_errorcode', None)
        if code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return api_error(APIError(503, 'DATABASE_BUSY', 'Dữ liệu đang bận. Vui lòng thử lại.'))
        app.logger.error('Database operation failed', exc_info=True)
        return api_error(APIError(500, 'DATABASE_ERROR', 'Không thể xử lý dữ liệu.'))

    @app.after_request
    def response_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        if request.path.startswith('/api/'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    return app
