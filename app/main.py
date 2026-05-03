from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates


from app.ros_bridge_sim import start_ros, toggle_emergency_stop, latest_telemetry, history
from app.simulated_camera import generate_camera_feed_ros, start_camera_ros, latest_frame   


import threading

threading.Thread(target=start_ros, daemon=True).start()


app = FastAPI(title="ABB Robot Web Dashboard")

app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates")


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


@app.get("/telemetry")
def telemetry():
    return latest_telemetry


@app.get("/history")
def history_endpoint():
    return history


@app.post("/emergency-stop")
def emergency_stop():
    state = toggle_emergency_stop()
    return {"emergency_stop": state}



@app.get("/video")
def video_feed():
    return StreamingResponse(
        generate_camera_feed_ros(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )

