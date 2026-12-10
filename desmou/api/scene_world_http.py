"""Route of the scene engine's worlds (D442, desmou.scene_world).

GET /scene-world/<id>   the checked world, its asset index and (for a scene) its quality profiles; public data, no session
                        (the startup picture may ask before the session is claimed, D435), the same Host/Origin checks as
                        every request; ETag = the answer's SHA-256, If-None-Match answers 304; 404 for an unknown id and
                        for a scene whose assets are not installed (D436: no scene without its files).
"""
from desmou.scene_world import WorldError


def serve(handler):
    wid = handler.path[len('/scene-world/'):]
    try:
        answer, body, digest = handler.server.scene_worlds.get(wid)
    except (KeyError, WorldError):
        return handler.deny(404)
    if answer['world']['kind'] == 'scene' and not handler.server.scene_assets.installed():
        return handler.deny(404)
    etag = '"' + digest + '"'
    if handler.one('If-None-Match') == etag:
        return handler.reply(304, b'', 'application/json; charset=utf-8', cache='no-cache', headers={'ETag': etag})
    return handler.reply(200, body, 'application/json; charset=utf-8', cache='no-cache', headers={'ETag': etag})
