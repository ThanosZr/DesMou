"""Loopback-only HTTP/JSON boundary; fixed bundled assets and no CORS."""
import hmac
import os
from collections import OrderedDict
from contextlib import ExitStack
import json
import re
import secrets
import socket
import socketserver
import sys
import sqlite3
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from desmou import __version__
from desmou.api.peer import same_user
from desmou.api.workspace import read_catalogue
from desmou.api.planner import PlannerAPI
from desmou.api.layout import LayoutAPI
from desmou.api.settings import DraftStore, SettingsAPI
from desmou.core.settings import forum_host
from desmou.api.pdf_external import ExternalPdfs
from desmou.api.pdf_http import cancel_pdf, external_pdf, serve_external, serve_pdf, serve_text
from desmou.api.pdf_requests import PDFRequests
from desmou.api.pdf_raster_cache import RasterCache
from desmou.api.pdf_compile_cache import CompiledPDF
from desmou.api.native_windows import NativeWindows
from desmou.api.inbox import MAX_FILE as MAX_IMPORT, Inbox
from desmou.api.community import CommunityFiles
from desmou.api.forum_window import DiscordWindow, ForumWindow, GitHubWindow
from desmou.api.pdf_preview import renderer_missing
from desmou.api.features import state as features_state
from desmou.api import navigator_model_http
from desmou.api import scene_assets_http, flight_http
from desmou.api import scene_engine_http
from desmou.api import scene_world_http
from desmou.scene_assets import SceneAssets
from desmou.scene_engine import SceneEngine
from desmou.scene_world import Worlds
from desmou.navigator_model import NavigatorModels
from desmou.api.pdf_runtime import install_job
from desmou.api import documents as documents_http
from desmou.api import organize as organize_http
from desmou.api import annotations as annotations_http
from desmou.api import ink as ink_http
from desmou.api import ocr_http
from desmou.ocr_model import OcrModels
from desmou.api import chat as chat_http
from desmou.api import feed as feed_http  # plan D (D360): the «Τι νέο» feed
from desmou.api import pm as pm_http  # D375: the private conversations
from desmou.api import posts as posts_http  # D413 (S1): profiles and posts for chosen friends
from desmou.api import workflow as workflow_http
from desmou.api import search as search_http
from desmou.api import file_view
from desmou.api import infra_http  # track G (USER D320–D322): DesMou's infrastructure
from desmou.documents import Documents
from desmou.documents.assets import Assets
from desmou.documents.latex import LatexRunner
from desmou.library import RevisionConflict
from desmou.core.calendar import HOST as CALENDAR_HOST, calendar_link
from desmou.core.infra import Infra
from desmou.portable import pairs, reject
from desmou.sync import SyncService, public_handlers, valid_path
from desmou.workers.scheduler import Busy, Scheduler, demo

PAGE_POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self' blob:; media-src 'self'; "
               "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
# D441 (the owner's yes): Rapier's WebAssembly is compiled only in the scene's physics worker, so that one response
# alone allows 'wasm-unsafe-eval'; a worker takes its policy from its own response, and the page keeps PAGE_POLICY.
WORKER_POLICIES = {'/scene/physics-worker.js': "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'"}

OCEAN_DRIVE_FILES = {
    'dialog.js': 'text/javascript; charset=utf-8', 'drive.js': 'text/javascript; charset=utf-8',
    'world.js': 'text/javascript; charset=utf-8', 'credits.html': 'text/html; charset=utf-8',
    **{name + '.js': 'text/javascript; charset=utf-8' for name in ('facades', 'traffic', 'vehicles', 'physics-client',
                                                                 'cockpit', 'motion', 'street-light', 'coachwork', 'driver', 'bodywork',
                                                                 'human', 'portrait', 'coast', 'hands', 'assembly',
                                                                 'route', 'island', 'mediterranean', 'balearic', 'pearl', 'tailor', 'village', 'plaza', 'finishes', 'surfaces', 'pass')},
    **{'assets/' + name + '.webp': 'image/webp' for name in (
        'asphalt', 'asphalt-normal', 'paving', 'sand', 'grass', 'palm', 'avalon', 'beacon',
        'beacon-wing', 'colony', 'colony-night', 'boulevard', 'neighbor', 'shop-avalon', 'shop-day', 'shop-night')},
    **{'assets/' + name + '.glb': 'model/gltf-binary' for name in ('palm_straight', 'palm_bend', 'car', 'human-head')},
}

ASSETS = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
          '/app.css': ('app.css', 'text/css; charset=utf-8'),
          '/theme.css': ('theme.css', 'text/css; charset=utf-8'),  # D2: the colours of the light and dark themes
          '/shell.css': ('shell.css', 'text/css; charset=utf-8'),  # D3: the shell (the only layout since D346)
          '/social.css': ('social.css', 'text/css; charset=utf-8'),  # D346: the social look (Threads, Discord, Instagram) over the shell
          '/shell.js': ('shell.js', 'text/javascript; charset=utf-8'),  # D3b–D3e, G3: the mockup's screens in «Νέα», the statistics
          '/navhistory.js': ('navhistory.js', 'text/javascript; charset=utf-8'),  # S2a (D420): back and forward, the rail at the top
          '/planner.js': ('planner.js', 'text/javascript; charset=utf-8'),
          '/planner.css': ('planner.css', 'text/css; charset=utf-8'),
          '/docking.js': ('docking.js', 'text/javascript; charset=utf-8'),
          '/docking.css': ('docking.css', 'text/css; charset=utf-8'),
          '/windows.js': ('windows.js', 'text/javascript; charset=utf-8'),
          '/discovery.js': ('discovery.js', 'text/javascript; charset=utf-8'),
          '/settings.js': ('settings.js', 'text/javascript; charset=utf-8'),
          '/forum.js': ('forum.js', 'text/javascript; charset=utf-8'),
          '/coursemap.js': ('coursemap.js', 'text/javascript; charset=utf-8'), '/coursemap.css': ('coursemap.css', 'text/css; charset=utf-8'),
          '/organize.js': ('organize.js', 'text/javascript; charset=utf-8'), '/organize.css': ('organize.css', 'text/css; charset=utf-8'),
          '/annotations.js': ('annotations.js', 'text/javascript; charset=utf-8'),
          '/pdftools.js': ('pdftools.js', 'text/javascript; charset=utf-8'),  # USER D231 (4)
          # USER D186: the chat with Discord-like channels (desmou.api.chat).
          '/chat.js': ('chat.js', 'text/javascript; charset=utf-8'), '/chat.css': ('chat.css', 'text/css; charset=utf-8'),
          # D378: DesMou's identity: the stylesheet and the script of the mark, the startup motion, and the pictures (all outlined vector artwork, served from here).
          '/brand.css': ('brand.css', 'text/css; charset=utf-8'), '/brand.js': ('brand.js', 'text/javascript; charset=utf-8'),
          **{'/brand/desmou/' + n: ('brand/desmou/' + n, 'image/svg+xml') for n in ('icon.svg', 'wordmark-light.svg', 'wordmark-dark.svg', 'logo-light.svg', 'logo-dark.svg', 'intro.svg', 'scene-miami.svg', 'scene-miami-still.svg', 'hero-miami-sky.svg', 'hero-miami-city.svg', 'hero-miami-street.svg', 'hero-miami-still.svg')},
          # D375: the private conversations of the chat (desmou.api.pm).
          '/pm.js': ('pm.js', 'text/javascript; charset=utf-8'), '/pmgroups.js': ('pmgroups.js', 'text/javascript; charset=utf-8'), '/pm.css': ('pm.css', 'text/css; charset=utf-8'),
          # USER D216: "What DesMou does" (one registry for the view and the Navigator).
          '/features.js': ('features.js', 'text/javascript; charset=utf-8'), '/features.css': ('features.css', 'text/css; charset=utf-8'),
          '/connections.js': ('connections.js', 'text/javascript; charset=utf-8'), '/connections.css': ('connections.css', 'text/css; charset=utf-8'),  # D7: the map of connections
          '/imgtex.js': ('imgtex.js', 'text/javascript; charset=utf-8'),  # D386: image → equation from anywhere
          '/feed.js': ('feed.js', 'text/javascript; charset=utf-8'), '/feed.css': ('feed.css', 'text/css; charset=utf-8'),  # D360: the «Τι νέο» feed
          '/people.js': ('people.js', 'text/javascript; charset=utf-8'), '/people.css': ('people.css', 'text/css; charset=utf-8'),  # D413 (S1): profiles and posts for chosen friends
          '/navmodel.js': ('navmodel.js', 'text/javascript; charset=utf-8'),  # USER D222: the optional model
          '/threads.js': ('threads.js', 'text/javascript; charset=utf-8'),  # D426: related discussions
          '/spaces.js': ('spaces.js', 'text/javascript; charset=utf-8'),  # S2b: the three spaces
          '/ocean.js': ('ocean.js', 'text/javascript; charset=utf-8'),  # D428: the Ocean Drive engine
          **{'/ocean-drive/' + name: ('ocean-drive/' + name, mime)
             for name, mime in OCEAN_DRIVE_FILES.items() if not name.startswith('assets/')},
          '/ocean-presentation.js': ('ocean-presentation.js', 'text/javascript; charset=utf-8'),
          '/scene-gate.js': ('scene-gate.js', 'text/javascript; charset=utf-8'),  # D446: which engine draws the scene
          '/scene/physics-worker.js': ('scene/physics-worker.js', 'text/javascript; charset=utf-8'),  # D441: Rapier's worker (its own policy)
          '/scene/vehicle-motion.js': ('scene/vehicle-motion.js', 'text/javascript; charset=utf-8'),
          '/scene/rb/contract.js': ('scene/rb/contract.js', 'text/javascript; charset=utf-8'),  # D441: the render-backend contract
          '/scene/rb/record.js': ('scene/rb/record.js', 'text/javascript; charset=utf-8'),
          '/scene/rb/three.js': ('scene/rb/three.js', 'text/javascript; charset=utf-8'),  # the one file that imports three.js
          # D449 (P2): the three backend's own shaders, the Radiance reader, the day's cycle, the sky, light, lamps and water
          '/scene/rb/three-glsl.js': ('scene/rb/three-glsl.js', 'text/javascript; charset=utf-8'),
          '/scene/rb/hdr.js': ('scene/rb/hdr.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/timecycle.js': ('scene/parts/timecycle.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/sky-parts.js': ('scene/parts/sky-parts.js', 'text/javascript; charset=utf-8'),
          # D451 (P3, P4): the final image (the post chain, the grades, the post and debug parts) and the city (hotels, traffic)
          '/scene/rb/three-post.js': ('scene/rb/three-post.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/post-parts.js': ('scene/parts/post-parts.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/grade.js': ('scene/parts/grade.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/city.js': ('scene/parts/city.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/city-parts.js': ('scene/parts/city-parts.js', 'text/javascript; charset=utf-8'),
          # D443: the scene engine's core, the Navigator's globe (its parts and its mount) and the page's glue
          '/scene/core.js': ('scene/core.js', 'text/javascript; charset=utf-8'),
          '/scene/globe.js': ('scene/globe.js', 'text/javascript; charset=utf-8'),
          '/scene/harness.js': ('scene/harness.js', 'text/javascript; charset=utf-8'),  # P0.6: the measurement
          # D446 (P1): the Ocean Drive scene on the engine: its mount, its parts and where the world's rules put things
          '/scene/scene.js': ('scene/scene.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/ocean-parts.js': ('scene/parts/ocean-parts.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/layout.js': ('scene/parts/layout.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/globe-layout.js': ('scene/parts/globe-layout.js', 'text/javascript; charset=utf-8'),
          '/scene/parts/globe-parts.js': ('scene/parts/globe-parts.js', 'text/javascript; charset=utf-8'),
          '/globe.js': ('globe.js', 'text/javascript; charset=utf-8'), '/globe.css': ('globe.css', 'text/css; charset=utf-8'),
          '/focus.js': ('focus.js', 'text/javascript; charset=utf-8'), '/focus.css': ('focus.css', 'text/css; charset=utf-8'),
          '/workflow.js': ('workflow.js', 'text/javascript; charset=utf-8'), '/workflow.css': ('workflow.css', 'text/css; charset=utf-8'),
          '/online.js': ('online.js', 'text/javascript; charset=utf-8'), '/online.css': ('online.css', 'text/css; charset=utf-8'),
          '/study.js': ('study.js', 'text/javascript; charset=utf-8'), '/study.css': ('study.css', 'text/css; charset=utf-8'),
          '/navigator.js': ('navigator.js', 'text/javascript; charset=utf-8'),
          '/inbox.js': ('inbox.js', 'text/javascript; charset=utf-8'),
          '/markdown.js': ('markdown.js', 'text/javascript; charset=utf-8'),
          '/docs.js': ('docs.js', 'text/javascript; charset=utf-8'), '/docs.css': ('docs.css', 'text/css; charset=utf-8'),
          '/doctools.js': ('doctools.js', 'text/javascript; charset=utf-8'),
          # T007 slice 8 (D144): find/replace, Markdown -> LaTeX, source <-> preview/PDF.
          '/findbar.js': ('findbar.js', 'text/javascript; charset=utf-8'), '/mdtex.js': ('mdtex.js', 'text/javascript; charset=utf-8'),
          '/srcsync.js': ('srcsync.js', 'text/javascript; charset=utf-8'),
          '/firefly.js': ('firefly.js', 'text/javascript; charset=utf-8'),
          '/firefly.css': ('firefly.css', 'text/css; charset=utf-8'),
          '/sky.js': ('sky.js', 'text/javascript; charset=utf-8'), '/sky.css': ('sky.css', 'text/css; charset=utf-8'),
          '/pdf-viewer.js': ('pdf_viewer.js', 'text/javascript; charset=utf-8'),
          '/pdf-viewer.css': ('pdf_viewer.css', 'text/css; charset=utf-8'),
          '/file-viewer.js': ('file_viewer.js', 'text/javascript; charset=utf-8'),
          # D064 auxiliary window shell: no credential, no application state.
          '/viewhost.html': ('viewhost.html', 'text/html; charset=utf-8'), '/viewhost.js': ('viewhost.js', 'text/javascript; charset=utf-8')}
READER_ASSETS = frozenset({
    '/online.js', '/online.css', '/theme.css', '/docs.css', '/study.css', '/pdf-viewer.css', '/workflow.css',
    '/markdown.js', '/study.js', '/pdf-viewer.js', '/workflow.js', '/brand/desmou/icon.svg',
})
READER_POSTS = frozenset({
    '/api/session-claim', '/api/shutdown', '/api/pdf-preview', '/api/pdf-cancel', '/api/pdf-external',
    '/api/workflow/board', '/api/workflow/board/open', '/api/workflow/published/open', '/api/workflow/offline',
    *('/api/workflow/study/' + action for action in (
        'open', 'variant', 'matches', 'page', 'statement', 'statement/file', 'release', 'recent',
        'reconnect', 'drafts', 'history', 'draft', 'notes', 'read', 'edit', 'attempt', 'note', 'search')),
})
ROOT = Path(__file__).resolve().parents[2] / 'web'
# Serve the approved MP4 as one seekable URL. Never concatenate it in memory
# or expose the individual storage paths to the browser.
FIREFLY_URL = '/ocean-drive/media/Mia-Thesi-Final-1080p.mp4'
FIREFLY_PARTS = tuple(ROOT / f'{FIREFLY_URL[1:]}.{n:02}' for n in range(11))

# Bundled, licensed public scenery; kept out of the eager startup asset cache.
OCEAN_MEDIA = {f'/ocean-drive/media/{name}': (ROOT / 'ocean-drive' / 'media' / name, mime)
               for name, mime in {'nephele.webp': 'image/webp',
                                  'day.mp4': 'video/mp4', 'night.mp4': 'video/mp4',
                                  'day.webm': 'video/webm', 'night.webm': 'video/webm',
                                  'day.webp': 'image/webp', 'night.webp': 'image/webp',
                                  'ibiza-flight.mp4': 'video/mp4', 'music.flac': 'audio/flac',
                                  'ibiza-flight.webm': 'video/webm', 'effects.flac': 'audio/flac',
                                  'toast.png': 'image/png',
                                  'ibiza-home.webp': 'image/webp'}.items()}
OCEAN_MEDIA.update({f'/ocean-drive/{name}': (ROOT / 'ocean-drive' / name, mime)
                    for name, mime in OCEAN_DRIVE_FILES.items() if name.startswith('assets/')})

# R56 (iteration 11): small JSON requests of the Inbox, attachments and Forum window.
INBOX_POSTS = ('/api/inbox/discard', '/api/inbox/attach', '/api/inbox/reveal', '/api/attachments/remove', '/api/forum-window/forget',
               '/api/inbox/test-dump', '/api/inbox/test-dump-remove',  # D394: one random «test dump to be deleted» PDF per course, and their removal
               '/api/discord/open', '/api/discord/status', '/api/discord/forget')  # D180: the ΣΗΜΜΥ Discord window


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False
    # Listen backlog (socketserver default 5). Every reply closes its connection, so a burst
    # of requests is a burst of new connections: one separate window loads 7 resources while
    # its views fetch rasters, and Chromium opens up to 6 connections per socket group.
    # When the backlog is full, Windows refuses the connection (the request fails at network
    # level in the browser; Windows CI, iteration 06) where Linux retries the SYN after 1 s.
    # Pending connections hold no thread; the 8 request slots still bound concurrent work.
    request_queue_size = 64

    def __init__(self, workspace_root=None, *, solutions=False):
        self.solutions = solutions
        self.startup_profile = None
        self.workspace_root = workspace_root
        self.catalogue_slot = threading.BoundedSemaphore(1)
        self.planner_slot = threading.BoundedSemaphore(1)
        self.planner = PlannerAPI(workspace_root)
        self.layout_slot = threading.BoundedSemaphore(1)
        self.layout = LayoutAPI(workspace_root)
        self.settings_slot = threading.BoundedSemaphore(1)
        self.settings = SettingsAPI(workspace_root)
        # Track G (USER D322): the School's infrastructure, at the address in the settings (or DESMOU_INFRA_URL);
        # «Δεν βρέθηκε υποδομή» without one. Its course files are kept in the cache folder for offline reading.
        self.infra = Infra(lambda: self.settings.read()['value']['infra']['url'], self.settings.root / 'cache')
        self.drafts_slot = threading.BoundedSemaphore(1)
        self.drafts = DraftStore(workspace_root)
        # D081 (PROPOSED, opt-in setting read at launch): static sub-resources cacheable.
        self.static_cache = False
        # Forum links (R54, links only) open in the system browser; tests replace this.
        self.opener = lambda url: webbrowser.open(url, new=2)
        # R56: the Inbox / private files and the optional Forum window. The launcher sets
        # browser_exe (the Chromium of the DesMou window); without one the Forum window is
        # unavailable and links keep opening in the system browser.
        self.inbox_slot = threading.BoundedSemaphore(1)
        self.inbox = Inbox(workspace_root)
        self.community = CommunityFiles(workspace_root)  # public PDFs opened from the GitHub view's other-people list
        self.forum_window = ForumWindow(workspace_root)
        self.discord_window = DiscordWindow(workspace_root)  # D180
        self.browser_exe = None
        self.app_host = 'app'  # USER D257: 'app' (a Chromium app window), 'window' (DesMou's own, embedded.py) or 'tab'
        # T007 slice 1 (D099): private study documents, the LaTeX adapter and pinned assets.
        self.documents_slot = threading.BoundedSemaphore(1)
        self.tex_probe_slot = threading.BoundedSemaphore(1)
        self.doc_assets = Assets(workspace_root)
        # Local opt-in only. A pre-existing workspace must never enable Ibiza.
        self.legacy_ibiza = os.environ.get('DESMOU_LEGACY_IBIZA') == '1'
        self.hd_flight = flight_http.FlightCache(workspace_root)
        self.scene_assets = SceneAssets(workspace_root)  # D432: the Ocean Drive scene's CC0 assets, installed on a press
        self.scene_engine = SceneEngine(workspace_root)  # D440: the scene engine's libraries (three.js, postprocessing, Rapier), installed on a press
        self.scene_worlds = Worlds(ROOT / 'scene' / 'worlds')  # D442: the worlds, checked by the backend, served at /scene-world/<id>
        self.documents = Documents(workspace_root, self.doc_assets)
        self.latex = LatexRunner()
        # T007 slice 4 (D122–D124): the private organization of the exam files and the course
        # folders on the disk (copies, opened in the file manager on request).
        self.organize_slot = threading.BoundedSemaphore(1)
        self.organize = organize_http.OrganizeAPI(workspace_root)
        self.folders = organize_http.CourseFolders(
            workspace_root, self.organize, self.documents, self.inbox, lambda: read_catalogue(workspace_root),
            lambda: SyncService(workspace_root).cache)
        self.folders.revealer = lambda folder: self.inbox.revealer(folder)
        # T007 slice 5 (D127): private comments on PDF pages, also copied into the course folders.
        self.annotations_slot = threading.BoundedSemaphore(1)
        self.annotations = annotations_http.AnnotationsAPI(workspace_root)
        self.ink = ink_http.InkAPI(workspace_root, self.inbox)  # USER D231 (4): drawings on PDF pages
        self.folders.annotations = self.annotations
        # T008/T009 (USER D135): the Mplas GitHub workflow (sign-in, submissions, reviews, key,
        # Forum post); GitHub is called from the backend only, after the person's action.
        self.workflow_slot = threading.BoundedSemaphore(4)
        self.workflow = workflow_http.WorkflowAPI(workspace_root, self.documents, self.settings)
        self.workflow.open_link = self.open_link
        self.workflow.revealer = lambda folder: self.inbox.revealer(folder)
        self.workflow.community = self.community
        self.github_window = GitHubWindow(workspace_root)
        self.workflow.open_window = lambda url, keep: self.github_window.open(self.browser_exe, url, keep) if self.browser_exe else None
        # USER D186: the chat (Discord-like categories and channels); its log is community data,
        # the pseudonym's key and the view preferences private; opened on first use, no network.
        self.chat_slot = threading.BoundedSemaphore(1)
        self.chat = chat_http.ChatAPI(workspace_root)
        self.feed_slot = threading.BoundedSemaphore(1)  # plan D (D360): the feed reads the fold and the public cache's manifests, one question at a time
        self.feed = feed_http.FeedAPI(workspace_root, self.chat)
        self.pm = pm_http.PmAPI(workspace_root, self.chat)  # D375: private conversations (local transport; the relay is not connected)
        self.chat.pm_provider = self.pm  # D413 (S1): the private exchange on the local network, while its own switch is on
        self.pm_slot = threading.BoundedSemaphore(1)
        self.navigator_models = NavigatorModels(workspace_root)
        self.ocr_models = OcrModels(workspace_root)  # USER D240: image → LaTeX, nothing loaded until asked  # USER D222: optional, nothing loaded until asked
        if not solutions:
            self.chat.lan_resume()  # D202: only if the person left the local-network connection on
        # T007 slice 2 (D105/D106): the local search index, in memory, built on first use.
        self.search_slot = threading.BoundedSemaphore(1)
        self._search = None
        # T007 slice 2 (D109): viewers for every file type (images, text, archives, info).
        self.file_slot = threading.BoundedSemaphore(2)
        self.pdf_slot = threading.BoundedSemaphore(2)
        self.pdf_requests = PDFRequests()
        self.pdf_rasters = RasterCache()
        self.pdf_compiler = CompiledPDF()
        self.native_windows = NativeWindows()
        self.slots = threading.BoundedSemaphore(8)
        self.shed_connections = 0  # connections closed unanswered because every slot was busy
        self.pdf_failures, self._pdf_failures_lock = {}, threading.Lock()  # redacted key -> count (bounded)
        self.secret = secrets.token_urlsafe(32)
        # D080: the session secret never goes on a command line (on Linux every account can
        # read /proc/<pid>/cmdline). A launched window gets a one-time ticket instead and
        # exchanges it at /api/session-claim; on Linux only a socket of this account may.
        self._launch_lock = threading.Lock()
        self._launch_ticket = None  # (ticket, deadline) of the one outstanding ticket
        self._launch_used = []      # consumed tickets, to recognise a replay
        self.launch_replayed = False
        self.ready, self.stop = threading.Event(), threading.Event()
        # D179: the PDF viewer's "Install the PDF renderer" button (pinned, checked; on the person's click only).
        self.pdf_texts, self.pdf_text_lock = OrderedDict(), threading.Lock()  # USER D231 (4): page texts by PDF hash
        self.pdf_external = ExternalPdfs()  # USER D231 (3): Chromium's viewer, on a click, while the renderer is missing
        self.scheduler = Scheduler({'demo': demo, **public_handlers(workspace_root), 'pdf-renderer-install': install_job})
        self.assets = {p: ((ROOT / name).read_bytes(), mime) for p, (name, mime) in ASSETS.items()
                       if not solutions or p in READER_ASSETS}
        if solutions:
            self.solutions_reader()
        super().__init__(('127.0.0.1', 0), Handler)
        self.host = f'127.0.0.1:{self.server_port}'
        self.origin = 'http://' + self.host

    INTRO_OFF = (b'<html lang="en" data-shell="new">', b'<html lang="en" data-shell="new" data-intro="off">')

    def document_for(self, data):
        """D384: the page itself says, from its first byte, that the person turned the startup picture off (Settings ▸ Open views):
        the picture plays when web/brand.js loads, before any setting could be fetched, and the browser's storage is no place for it
        (each launch has its own profile and port). The attribute is a constant, nothing the person typed; a setting that cannot be
        read leaves the picture on."""
        try:
            w = self.settings.read()['value']['workspace']
            off = w['intro'] is False
        except Exception:
            return data
        # S2 (D414 (b), D412 (3)): the rail in one colour, or at the top, is also known from the first paint, so the menu does not jump
        # when the settings arrive; the colour and the left are the defaults and write nothing. Constants only, as above.
        extra = (b' data-rail="mono"' if w.get('rail') == 'mono' else b'') + (b' data-rail-place="top"' if w.get('rail_place') == 'top' else b'')
        # D426: the courses list kept beside the rail (the default hides it behind its «Εμφάνιση» tab); S2b: a space other than «Όλα μαζί».
        extra += b' data-courses="pinned"' if w.get('courses_panel') == 'pinned' else b''
        extra += {'courses': b' data-space="courses"', 'community': b' data-space="community"'}.get(w.get('space'), b'')
        # Only an explicit alternative to the Ibiza flight needs a marker.
        engine = w.get('scene_engine')
        extra += {'miami-3d': b' data-scene-engine="miami"', 'ibiza-poster': b' data-scene-engine="poster"',
                  'classic-scene': b' data-scene-engine="classic"', 'photo-film': b' data-scene-engine="film"',
                  'still': b' data-scene-engine="still"'}.get(engine, b'')
        if w.get('scene') is True and engine == 'deprecated-procedural':
            extra += b' data-scene="on" data-scene-engine="new"'
            extra += {t: b' data-scene-quality="' + t.encode() + b'"' for t in ('low', 'medium', 'high', 'ultra')}.get(w.get('scene_quality'), b'')
        if w.get('flight_loop') is False:
            extra += b' data-flight-loop="off"'
        if w.get('flight_music') is False:
            extra += b' data-flight-music="off"'
        if w.get('flight_sound'):
            extra += b' data-flight-sound="on"'
        if w.get('flight_effects') is False:
            extra += b' data-flight-effects="off"'
        if w.get('flight_photo') == 'toast':
            extra += b' data-flight-photo="toast"'
        if w.get('flight_hd'):
            extra += b' data-flight-hd="on"'
        if getattr(self, 'legacy_ibiza', False):
            extra += b' data-legacy-ibiza="on"'
        page = data.replace(*self.INTRO_OFF, 1) if off else data
        if extra:
            head = self.INTRO_OFF[1] if off else self.INTRO_OFF[0]
            page = page.replace(head, head[:-1] + extra + b'>', 1)
        if self.workflow.demo:
            page = page.replace(b'<html ', b'<html data-demo="true" ', 1)
        return page

    def server_bind(self):
        """Bind without http.server's `socket.getfqdn(host)`: that reverse DNS lookup of
        127.0.0.1 took 35 s of every start on a macOS runner (D197, T014-A measurement), from
        the source as from a package. DesMou never uses `server_name`."""
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name, self.server_port = host, port

    @property
    def search(self):
        if self._search is None:
            self._search = search_http.make_index(self)
        return self._search

    def open_external(self, url):
        """Open a Forum link in the system browser, only on the configured Forum host (R54,
        links only: nothing of the Forum is fetched by DesMou)."""
        host = forum_host(url)
        forum = self.settings.read()['value']['forum']
        configured = forum['url']
        if host is None or not configured or host != forum_host(configured):
            raise ValueError('not a link of the configured Forum')
        # R56: in the DesMou Forum window (isolated profile, downloads to the Inbox) if chosen
        # and a Chromium browser is known; otherwise the system browser, as before.
        if forum['window'] == 'app' and self.browser_exe:
            return {'opened': True, 'where': 'window', 'window': self.forum_window.open(self.browser_exe, url, forum['keep_signin'])}
        self.open_link(url)
        return {'opened': True, 'where': 'browser'}

    def open_discord(self, keep):
        """D180: the ΣΗΜΜΥ Discord at its fixed address, in the DesMou Discord window when a
        Chromium browser is known (the person signs in there), otherwise the system browser."""
        if self.browser_exe:
            return {'opened': True, 'where': 'window', 'window': self.discord_window.open(self.browser_exe, DiscordWindow.URL, keep)}
        self.open_link(DiscordWindow.URL)
        return {'opened': True, 'where': 'browser'}

    def open_link(self, url):
        """Wait for dispatch on the request worker. A refused launch is not a success."""
        if self.opener(url) is False:
            raise OSError('browser refused to open')

    def configured_forum_host(self):
        url = self.settings.read()['value']['forum']['url']
        return forum_host(url) if url else None

    def inbox_state(self):
        listing = self.inbox.list()
        host = self.configured_forum_host()
        for entry in listing['entries']:
            entry['forum'] = bool(host and entry['source'] == host)
        listing['forum_host'] = host
        listing['forum_window'] = self.forum_window.status(self.browser_exe)
        return listing

    def solutions_reader(self, *, demo=False):
        """Install the separate entry point before launch. Never reuse a saved GitHub login."""
        from desmou.workflow.auth import Credentials, MemoryStore
        self.workflow.credentials = Credentials(MemoryStore())
        self.workflow.demo = demo
        for ext, mime in [('html', 'text/html'), ('css', 'text/css'), ('js', 'text/javascript')]:
            name = 'solutions.' + ext
            body = (ROOT / name).read_bytes()
            if demo and ext == 'html':
                body = body.replace(b'<html ', b'<html data-demo="true" ', 1)
            self.assets['/' + name] = (body, mime + '; charset=utf-8')

    def issue_launch_ticket(self, ttl=30):
        """One-time ticket for the URL of a launched window. The launcher issues one; a test
        harness that starts several browsers on one server issues one per start, and an unused
        earlier ticket simply becomes invalid. The launcher waits at most 20 s for readiness,
        so 30 s covers a slow first start."""
        ticket = secrets.token_hex(32)
        with self._launch_lock:
            self._launch_ticket = (ticket, time.monotonic() + ttl)
        return ticket

    def claim_launch(self, ticket):
        """Exchange the outstanding ticket for the session secret, once. A second use of a
        consumed ticket means that another process holds it, so the service stops (fail
        closed): either the other process claimed first and now loses the session, or it
        replays after the window did. Returns the secret or None."""
        with self._launch_lock:
            current = self._launch_ticket
            if current is not None and hmac.compare_digest(ticket, current[0]):
                self._launch_ticket = None
                self._launch_used.append(ticket)
                del self._launch_used[:-16]
                checked = time.monotonic()
                if self.startup_profile is not None:
                    self.startup_profile.claim(current[1] - checked)
                return self.secret if checked <= current[1] else None
            if not any(hmac.compare_digest(ticket, used) for used in self._launch_used):
                return None
            self.launch_replayed = True
        self.stop.set()
        return None

    def note_pdf_failure(self, diagnostic):
        """Count a failed render by its redacted category, e.g. 'worker_exit rc=1 guest/Trap
        trap=OUT_OF_FUEL' (allowlisted names and codes only; developer diagnostics, never
        sent to the client). At most 32 distinct keys; further ones count as 'other'."""
        worker = diagnostic.get('worker') or {}
        key = ' '.join(str(part) for part in (
            diagnostic.get('category', 'other'),
            'rc=%s' % diagnostic['returncode'] if diagnostic.get('returncode') not in (None, 0) else None,
            '/'.join(str(worker[k]) for k in ('stage', 'error') if k in worker) or None,
            *('%s=%s' % (k, worker[k]) for k in ('reason', 'trap', 'errno', 'winerror', 'record') if k in worker),
            'errno=%s' % diagnostic['errno'] if diagnostic.get('errno') else None,
            'winerror=%s' % diagnostic['winerror'] if diagnostic.get('winerror') is not None else None,
        ) if part is not None)[:160]
        with self._pdf_failures_lock:
            if key not in self.pdf_failures and len(self.pdf_failures) >= 32:
                key = 'other'
            self.pdf_failures[key] = self.pdf_failures.get(key, 0) + 1

    def get_request(self):
        sock, address = super().get_request()
        if self.startup_profile is not None and not self.ready.is_set():
            # A local socket alone says nothing about the peer or its ticket.
            self.startup_profile.mark('connection')
        sock.settimeout(3)
        return sock, address

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shed_connections += 1  # accept loop only: one writer, count only
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        pass  # no request content or secrets in logs


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def one(self, name):
        values = self.headers.get_all(name, [])
        return values[0] if len(values) == 1 else None

    def reply_headers(self, status, length, mime, pdf_meta=None, cache='no-store', headers=None, policy=None):
        self.send_response(status)
        for k, v in {'Content-Type': mime, 'Content-Length': str(length), 'Cache-Control': cache,
                     'Content-Security-Policy': policy or PAGE_POLICY,
                     'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer',
                     'X-Frame-Options': 'DENY', 'Cross-Origin-Resource-Policy': 'same-origin', 'Connection': 'close'}.items():
            self.send_header(k, v)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        if pdf_meta is not None:
            self.send_header('X-DesMou-Page', str(pdf_meta[0]))
            self.send_header('X-DesMou-Pages', str(pdf_meta[1]))
        self.end_headers()

    def reply(self, status, data, mime='application/json; charset=utf-8', pdf_meta=None, cache='no-store', headers=None, policy=None):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.reply_headers(status, len(data), mime, pdf_meta, cache, headers, policy)
        self.wfile.write(data)

    def deny(self, status=403):
        self.reply(status, {'error': 'request rejected'})
        if sys.platform == 'win32' and self.command == 'POST':
            # Windows may reset the connection before the client sees a rejection
            # when the request body arrives in a separate packet. Send the denial
            # first, then discard a bounded tail. Never parse it or wait for a
            # declared length. The server always closes after one request.
            try:
                self.connection.shutdown(socket.SHUT_WR)
                end = time.monotonic() + 0.05
                left = 65536
                while left:
                    remaining = end - time.monotonic()
                    if remaining <= 0:
                        break
                    self.connection.settimeout(remaining)
                    block = self.connection.recv(min(left, 8192))
                    if not block:
                        break
                    left -= len(block)
            except OSError:
                pass

    def allowed(self, api=False, post=False):
        s = self.server
        origins = self.headers.get_all('Origin', [])
        if self.one('Host') != s.host or (origins and origins != [s.origin]) or (post and origins != [s.origin]):
            return False
        site = self.headers.get_all('Sec-Fetch-Site', [])
        if site and site not in (['same-origin'], ['none']):
            return False
        if api:
            token = self.one('X-DesMou-Session')
            if not token: return False
            if hmac.compare_digest(token.encode('utf-8'), s.secret.encode('utf-8')): return True
            if not re.fullmatch('[0-9a-f]{32,64}', token): return False
            if post and self.path == '/api/session-claim': return self.local_peer()
            if post and self.path == '/api/window-claim': return self.local_peer() and s.native_windows.can_claim(token)
            self.window_context = s.native_windows.auth(token)
            return self.window_context is not None and (self.path in (('/api/window-state','/api/window-return','/api/window-open','/api/pdf-preview','/api/pdf-cancel','/api/pdf-external','/api/pdf-text','/api/file-info','/api/file-bytes') if post else ('/api/catalogue','/api/window-self')))
        return True

    def local_peer(self):
        """D080: on Linux a launch claim is accepted only from a socket of this account."""
        try:
            server_end = self.connection.getsockname()[:2]
        except OSError:
            return False
        return same_user(self.client_address[:2], server_end)

    def mark_ready(self):
        s = self.server
        if s.startup_profile is not None:
            s.startup_profile.mark('ready')
        s.ready.set()
        return {'ready': True, 'profile_startup': s.startup_profile is not None, 'native_windows': s.native_windows.launch is not None, 'host': s.app_host}

    def ocean_media(self):
        with ExitStack() as opened:
            try:
                if self.path == flight_http.MEDIA:
                    streams, mime = [opened.enter_context(self.server.hd_flight.open_verified())], 'video/mp4'
                else:
                    if self.path == FIREFLY_URL:
                        paths, mime = FIREFLY_PARTS, 'video/mp4'
                    else:
                        path, mime = OCEAN_MEDIA[self.path]
                        paths = (path,)
                    streams = [opened.enter_context(path.open('rb')) for path in paths]
                sizes = [stream.seek(0, 2) for stream in streams]
            except OSError:
                return self.deny(404)
            size = sum(sizes)
            header = self.one('Range') if mime.startswith(('video/', 'audio/')) or mime == 'image/png' else None
            start, end = 0, size - 1
            headers = {'Accept-Ranges': 'bytes'}
            if header is not None:
                match = re.fullmatch(r'bytes=([0-9]{0,12})-([0-9]{0,12})', header)
                if match is None or not any(match.groups()):
                    return self.reply(416, b'', mime, headers={'Content-Range': f'bytes */{size}'})
                first, last = match.groups()
                start = int(first) if first else max(0, size - int(last))
                end = min(int(last), size - 1) if first and last else size - 1
                if start > end:
                    return self.reply(416, b'', mime, headers={'Content-Range': f'bytes */{size}'})
                headers['Content-Range'] = f'bytes {start}-{end}/{size}'
            remaining = end - start + 1
            self.reply_headers(206 if header is not None else 200, remaining, mime, headers=headers)
            for stream, length in zip(streams, sizes):
                if start >= length:
                    start -= length
                    continue
                stream.seek(start)
                start = 0
                while remaining:
                    chunk = stream.read(min(remaining, 256 * 1024))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
                if not remaining:
                    break

    def do_GET(self):
        if self.server.startup_profile is not None and not self.server.ready.is_set():
            self.server.startup_profile.mark('first_get')
        if not self.allowed():
            return self.deny()
        if self.path in self.server.assets:
            data, mime = self.server.assets[self.path]
            if self.path == '/':
                data = self.server.document_for(data)
            if self.server.startup_profile is not None and not self.server.ready.is_set():
                self.server.startup_profile.mark('document' if self.path == '/' else 'asset')
            # D081: the sub-resources hold no credential or private data and each launch has a
            # fresh profile and port; the document itself always stays no-store.
            cache = 'private, max-age=86400, immutable' if self.server.static_cache and self.path not in ('/', '/solutions.html') else 'no-store'
            return self.reply(200, data, mime, cache=cache, policy=WORKER_POLICIES.get(self.path))
        if self.server.solutions and not self.path.startswith(('/vendor/katex/', '/pdf-external/')):
            return self.deny()
        if self.path.startswith('/vendor/katex/'):
            return documents_http.katex_asset(self)
        if self.path.startswith('/scene-assets/'):
            return scene_assets_http.serve(self)
        if self.path.startswith('/scene-lib/'):
            return scene_engine_http.serve(self)
        if self.path in (flight_http.MEDIA, FIREFLY_URL) or self.path in OCEAN_MEDIA:
            return self.ocean_media()
        if self.path.startswith('/scene-world/'):
            return scene_world_http.serve(self)
        if self.path.startswith('/pdf-external/'):  # USER D231 (3): a navigation, so a ticket, not the session
            return serve_external(self, self.path[len('/pdf-external/'):])
        if not self.allowed(api=True):
            return self.deny()
        if self.path == '/api/windows': return self.reply(200, self.server.native_windows.list())
        if self.path == '/api/window-self':
            record = getattr(self, 'window_context', None)
            if record is None: return self.deny()
            try: return self.reply(200, self.server.native_windows.own_state(record))
            except KeyError: return self.deny()
        if self.path == '/api/status':
            return self.reply(200, {'version': __version__, 'offline': True})
        if scene_engine_http.handle(self, 'GET'):
            return
        if flight_http.handle(self, 'GET'):
            return
        if scene_assets_http.handle(self, 'GET'):
            return
        if navigator_model_http.handle(self, 'GET'):
            return
        if ocr_http.handle(self, 'GET'):
            return
        if infra_http.handle(self, 'GET'):
            return
        if self.path == '/api/features':  # USER D216: what works on this computer, for "What DesMou does"
            if getattr(self, 'window_context', None) is not None:
                return self.deny()
            return self.reply(200, features_state(self.server))
        if self.path == '/api/layout':
            if not self.server.layout_slot.acquire(timeout=2):
                return self.deny(429)
            try:
                raw = json.dumps(self.server.layout.read(), ensure_ascii=False).encode('utf-8')
                return self.deny(413) if len(raw) > 8 * 1024 * 1024 else self.reply(200, raw)
            except (OSError, ValueError, sqlite3.Error):
                return self.deny(503)
            finally:
                self.server.layout_slot.release()
        if self.path in ('/api/settings', '/api/planner-drafts'):
            return self.settings_request(None)
        if self.path in ('/api/inbox', '/api/attachments'):
            return self.inbox_request(None)
        if documents_http.handle(self, 'GET'):
            return
        if organize_http.handle(self, 'GET'):
            return
        if self.path == '/api/planner':
            if not self.server.planner_slot.acquire(timeout=2):
                return self.deny(429)
            try:
                raw = json.dumps(self.server.planner.read(), ensure_ascii=False).encode('utf-8')
                return self.deny(413) if len(raw) > 8 * 1024 * 1024 else self.reply(200, raw)
            except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error):
                return self.deny(503)
            finally:
                self.server.planner_slot.release()
        if self.path == '/api/catalogue':
            if not self.server.catalogue_slot.acquire(timeout=2):
                return self.deny(429)
            try:
                raw = json.dumps(read_catalogue(self.server.workspace_root), ensure_ascii=False).encode('utf-8')
                if len(raw) > 8 * 1024 * 1024:
                    return self.deny(413)
                return self.reply(200, raw)
            except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error):
                return self.deny(503)
            finally:
                self.server.catalogue_slot.release()
        if self.path.startswith('/api/jobs/'):
            try:
                return self.reply(200, self.server.scheduler.status(self.path[10:]))
            except KeyError:
                pass
        self.deny(404)

    # Checks per piece (D093, D157): a slot is released after the reply is written, so the page's
    # next request (a save, then a read) could find it still held and get a false 429 under load
    # (seen in test_settings); these slots wait up to 2 s as the T007/T008 routes always did.
    def settings_request(self, data):
        """GET (data None) or POST of the private settings or planner drafts."""
        s = self.server
        settings = self.path == '/api/settings'
        slot, store = (s.settings_slot, s.settings) if settings else (s.drafts_slot, s.drafts)
        if not slot.acquire(timeout=2):
            return self.deny(429)
        try:
            return self.reply(200, store.read() if data is None else store.write(data))
        except RevisionConflict:
            return self.deny(409)
        except (OSError, sqlite3.Error):
            return self.deny(503)
        except ValueError:
            return self.deny(400 if data is not None else 503)
        finally:
            slot.release()

    def inbox_request(self, data):
        """GET (data None) of the Inbox listing or the attachments, or one of INBOX_POSTS."""
        s = self.server
        if not s.inbox_slot.acquire(timeout=2):
            return self.deny(429)
        try:
            if data is None:
                return self.reply(200, s.inbox_state() if self.path == '/api/inbox' else s.inbox.attachments())
            if self.path == '/api/inbox/discard' and set(data) == {'name', 'sha256'}:
                return self.reply(200, s.inbox.discard(data['name'], data['sha256']))
            if self.path == '/api/inbox/attach':
                return self.reply(200, s.inbox.attach(data, s.configured_forum_host()))
            if self.path == '/api/inbox/reveal' and not data:
                return self.reply(200, s.inbox.reveal())
            if self.path == '/api/attachments/remove':
                return self.reply(200, s.inbox.detach(data))
            if self.path == '/api/inbox/test-dump':
                return self.reply(200, s.inbox.test_dump(data))
            if self.path == '/api/inbox/test-dump-remove' and not data:
                return self.reply(200, s.inbox.test_dump_remove())
            if self.path == '/api/forum-window/forget' and not data:
                return self.reply(200, s.forum_window.forget())
            if self.path == '/api/discord/open' and set(data) == {'keep'} and type(data['keep']) is bool:
                return self.reply(200, s.open_discord(data['keep']))
            if self.path == '/api/discord/status' and not data:
                return self.reply(200, {**s.discord_window.status(s.browser_exe), 'url': DiscordWindow.URL})
            if self.path == '/api/discord/forget' and not data:
                return self.reply(200, s.discord_window.forget())
            return self.deny(400)
        except RevisionConflict:
            return self.deny(409)
        except RuntimeError:
            return self.deny(409)  # the Forum window still uses the kept profile
        except KeyError:
            return self.deny(404)
        except OverflowError:
            return self.deny(413)
        except (ValueError, TypeError):
            return self.deny(400)
        except (OSError, sqlite3.Error):
            return self.deny(503)
        finally:
            s.inbox_slot.release()

    def inbox_import(self):
        """R56 drag-and-drop / file import: the raw bytes of one file, its name in the
        X-DesMou-Name header (percent-encoded UTF-8), at most MAX_IMPORT bytes."""
        s = self.server
        length, name = self.one('Content-Length'), self.one('X-DesMou-Name')
        if (self.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
                or len(length) > len(str(MAX_IMPORT)) or not 1 <= int(length) <= MAX_IMPORT
                or self.one('Content-Type') != 'application/octet-stream' or not name or len(name) > 2048 or not name.isascii()):
            return self.deny(400)
        try:
            name = unquote(name, errors='strict')
        except UnicodeDecodeError:
            return self.deny(400)
        if not s.inbox_slot.acquire(timeout=2):
            return self.deny(429)
        try:
            return self.reply(200, s.inbox.import_stream(name, self.rfile, int(length)))
        except (ValueError, TypeError):
            return self.deny(400)
        except OSError:
            return self.deny(503)
        finally:
            s.inbox_slot.release()

    def do_POST(self):
        if not self.allowed(api=True, post=True):
            return self.deny()
        if self.server.solutions and self.path not in READER_POSTS:
            return self.deny()
        if self.path == '/api/inbox/import':
            return self.inbox_import()
        if self.path == '/api/documents/import':
            return documents_http.import_asset(self)
        if documents_http.handle(self, 'POST'):
            return
        if organize_http.handle(self, 'POST'):
            return
        if ink_http.handle(self, 'POST'):
            return
        if ocr_http.handle(self, 'POST'):
            return
        if annotations_http.handle(self, 'POST'):
            return
        if workflow_http.handle(self, 'POST'):
            return
        if chat_http.handle(self, 'POST'):
            return
        if feed_http.handle(self, 'POST'):
            return
        if pm_http.handle(self, 'POST'):
            return
        if posts_http.handle(self, 'POST'):  # D413 (S1): profiles and posts, the same private API and slot as the conversations
            return
        if scene_engine_http.handle(self, 'POST'):
            return
        if flight_http.handle(self, 'POST'):
            return
        if scene_assets_http.handle(self, 'POST'):
            return
        if navigator_model_http.handle(self, 'POST'):
            return
        if infra_http.handle(self, 'POST'):
            return
        if self.path == '/api/search':
            return search_http.handle(self)
        if self.path in file_view.PATHS:
            return file_view.handle(self)
        length = self.one('Content-Length')
        private_request = self.path in ('/api/planner', '/api/layout', '/api/settings', '/api/planner-drafts')
        limit = 1048576 if private_request else 16384
        if (self.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
                or len(length) > len(str(limit)) or int(length) > limit or self.one('Content-Type') != 'application/json'):
            return self.deny(400)
        try:
            raw = self.rfile.read(int(length))
            if len(raw) != int(length):
                raise ValueError()
            data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject) if private_request or self.path in ('/api/pdf-preview', '/api/pdf-cancel', '/api/pdf-external', '/api/pdf-text', *INBOX_POSTS) else json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError()
            s = self.server
            windows = s.native_windows
            record = getattr(self, 'window_context', None)
            if self.path == '/api/session-claim' and not data:
                # The claim is the window's first request, so it also stands for /api/ready
                # (one round trip at startup, as before D080).
                secret = s.claim_launch(self.one('X-DesMou-Session'))
                return self.reply(200, {'session': secret, **self.mark_ready()}) if secret else self.deny()
            if self.path == '/api/window-claim' and not data:
                return self.reply(200, windows.claim(self.one('X-DesMou-Session')))
            if self.path == '/api/window-state' and record is not None:
                return self.reply(200, windows.update(record, data))
            if self.path == '/api/window-return' and record is not None:
                windows.return_child(record, data); return self.reply(200, {'returned': True})
            if self.path == '/api/window-open' and record is not None:
                windows.request_open(record, data); return self.reply(200, {'pending': True})
            if self.path == '/api/windows/create': return self.reply(200, windows.create(data))
            if self.path == '/api/windows/focus' and set(data) == {'id'}: return self.reply(200, windows.focus(data['id']))
            if self.path == '/api/windows/consume' and set(data) == {'id'}: return self.reply(200, {'ref':windows.consume_open(data['id'])})
            if self.path == '/api/windows/return' and set(data) in ({'id'}, {'id','drag'}): return self.reply(200, windows.request_return(data['id'], data.get('drag')))
            if self.path == '/api/windows/close' and set(data) in ({'id'}, {'id','drag'}): return self.reply(200, windows.close(data['id'], data.get('drag')))
            if self.path == '/api/pdf-preview':
                return serve_pdf(self, data)
            if self.path == '/api/pdf-cancel':
                return cancel_pdf(self, data)
            if self.path == '/api/pdf-external':
                return external_pdf(self, data)
            if self.path == '/api/pdf-text':
                return serve_text(self, data)
            if self.path == '/api/layout':
                if not s.layout_slot.acquire(timeout=2):
                    return self.deny(429)
                try:
                    return self.reply(200, s.layout.write(data))
                except RevisionConflict:
                    return self.deny(409)
                except (OSError, sqlite3.Error):
                    return self.deny(503)
                finally:
                    s.layout_slot.release()
            if self.path in ('/api/settings', '/api/planner-drafts'):
                return self.settings_request(data)
            if self.path in INBOX_POSTS:
                return self.inbox_request(data)
            if self.path == '/api/open-calendar':
                # USER D293, D294 (P3 (a)): Google Calendar's own page for one event of the planner, in the
                # system browser; the address is built here from a title and a start, never taken from the page.
                if not {'title', 'start'} <= set(data) <= {'title', 'start', 'hours'}:
                    raise ValueError()
                url = calendar_link(data['title'], data['start'], data.get('hours', 3))
                threading.Thread(target=s.opener, args=(url,), daemon=True).start()
                return self.reply(200, {'opened': True, 'where': 'browser', 'host': CALENDAR_HOST})
            if self.path == '/api/open-external':
                if set(data) != {'url'} or type(data['url']) is not str:
                    raise ValueError()
                if not s.settings_slot.acquire(timeout=2):
                    return self.deny(429)
                try:
                    return self.reply(200, s.open_external(data['url']))
                except sqlite3.Error:
                    return self.deny(503)
                finally:
                    s.settings_slot.release()
            if private_request:
                if not s.planner_slot.acquire(timeout=2):
                    return self.deny(429)
                try:
                    return self.reply(200, s.planner.write(data))
                except RevisionConflict:
                    return self.deny(409)
                except (OSError, sqlite3.Error, StopIteration):
                    return self.deny(503)
                finally:
                    s.planner_slot.release()
            if self.path == '/api/ready' and not data:
                return self.reply(200, self.mark_ready())
            if self.path == '/api/bootstrap-ready' and not data and s.startup_profile is not None and s.ready.is_set():
                s.startup_profile.mark('usable')
                s.startup_profile.usable.set()
                return self.reply(200, {'ready': True})
            if self.path == '/api/bootstrap-failed' and set(data) == {'stage'} and s.startup_profile is not None and s.ready.is_set():
                s.startup_profile.fail(data['stage'])
                return self.reply(200, {'received': True})
            if self.path == '/api/shutdown' and not data:
                self.reply(200, {'stopping': True})
                s.stop.set()
                return
            if self.path == '/api/jobs' and set(data) == {'revision', 'steps'}:
                if type(data['steps']) is not int or not 1 <= data['steps'] <= 200:
                    raise ValueError()
                key = s.scheduler.submit('demo', 'foundation-demo', data['revision'], {'steps': data['steps']})
                return self.reply(202, {'id': key})
            if self.path == '/api/public-sync':
                if set(data) != {'revision'}:
                    raise ValueError()
                key = s.scheduler.submit('public-sync', 'public-catalogue', data['revision'], {}, priority=2, timeout=60)
                return self.reply(202, {'id': key})
            if self.path == '/api/pdf-renderer/install':
                # D179, USER D230: the pinned asset (Windows/macOS) and the renderer's pinned
                # packages (every platform); never in a package, never libseccomp.
                missing = renderer_missing()
                if data or missing not in ('asset', 'runtime_asset', 'runtime'):
                    return self.deny(409 if not data else 400)
                key = s.scheduler.submit('pdf-renderer-install', 'pdf-renderer', 0, {'missing': missing}, priority=2, timeout=60)
                return self.reply(202, {'id': key})
            if self.path == '/api/public-download':
                if set(data) != {'snapshot', 'path'} or not isinstance(data['snapshot'], str) or not re.fullmatch('[0-9a-f]{64}', data['snapshot']):
                    raise ValueError()
                valid_path(data['path'])
                key = s.scheduler.submit('public-download', 'public-download', 0, data, timeout=60)
                return self.reply(202, {'id': key})
            if self.path.startswith('/api/jobs/') and self.path.endswith('/cancel') and not data:
                return self.reply(200, s.scheduler.cancel(self.path[10:-7]))
            return self.deny(404)
        except Busy:
            self.deny(429)
        except OSError:
            self.deny(503)
        except KeyError:
            self.deny(404)
        except (ValueError, TypeError, RecursionError, OverflowError):
            self.deny(400)

    def do_OPTIONS(self):
        self.deny()
