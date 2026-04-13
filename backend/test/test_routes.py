from main import app
print('FastAPI routes:')
for route in app.routes:
    if hasattr(route, 'methods'):
        path = getattr(route, 'path', '?')
        print(f'{route.methods} {path}')
