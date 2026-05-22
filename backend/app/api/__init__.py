from backend.app.api import alarms, auth, devices, health, playback, streams, users

routers = [
    health.router,
    auth.router,
    users.router,
    devices.router,
    streams.router,
    playback.router,
    alarms.router,
]

