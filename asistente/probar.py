"""Prueba rápida del asistente con una llamada real al modelo configurado en asistente/.env.

Uso (desde la raíz del repositorio):  python -m asistente.probar
"""
from .chat import rag


def main():
    cfg = rag.configuration()
    print(f"Proveedor: {cfg['label']} | modelo: {cfg['model']} | clave: {'configurada' if cfg['configured'] else 'FALTA'}")
    if not cfg['configured']:
        print('Falta la clave. Copia asistente/.env.example a asistente/.env y pega tu clave (sin comillas ni espacios).')
        return
    for pregunta in ('¿Quién califica a la reestructura?', '¿Cuál es la capital de Francia?'):
        print('\nPregunta:', pregunta)
        try:
            texto, refs, modo = rag.answer(pregunta, cfg)
            print('Respuesta:', texto)
            print('Modo:', modo, '| fuentes:', len(refs))
        except rag.ChatError as e:
            print('ERROR:', e.message)
            return
    print('\nSi la primera respondió con citas [1] y la segunda rechazó, todo funciona.')


if __name__ == '__main__':
    main()
