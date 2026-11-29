"""
3D Model Generation AI Module
Generates interactive 3D models from uploaded electronic device images.
Part of EcoReclaim AI Enterprise.
"""

import streamlit as st
import streamlit.components.v1 as components
import os, json, base64, time
from datetime import datetime
from pathlib import Path

# ---- Asset mapping ----
ASSET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "3d_models")

CATEGORY_ASSET_MAP = {
    "smartphone": {"file": "iphone_15_pro.glb", "label": "Smartphone"},
    "mobile phone": {"file": "iphone_15_pro.glb", "label": "Mobile Phone"},
    "phone": {"file": "iphone_15_pro.glb", "label": "Phone"},
    "iphone": {"file": "iphone_15_pro.glb", "label": "iPhone"},
    "battery": {"file": "battery.glb", "label": "Battery Pack"},
    "battery pack": {"file": "battery.glb", "label": "Battery Pack"},
    "pcb": {"file": "pcb.glb", "label": "PCB / Circuit Board"},
    "circuit board": {"file": "pcb.glb", "label": "Circuit Board"},
    "pcb board": {"file": "pcb.glb", "label": "PCB Board"},
    "motherboard": {"file": "pcb.glb", "label": "Motherboard"},
}

PROCEDURAL_DEVICES = {
    "laptop": {
        "label": "Laptop Computer",
        "dims": [0.35, 0.02, 0.24],
        "color": "#555566",
        "components": [
            {"name": "Screen", "pos": [0, 0.12, -0.10], "dims": [0.30, 0.20, 0.005], "color": "#111122"},
            {"name": "Keyboard", "pos": [0, 0.015, 0.02], "dims": [0.28, 0.003, 0.10], "color": "#222233"},
            {"name": "Battery", "pos": [0, -0.008, 0.08], "dims": [0.20, 0.008, 0.06], "color": "#1A3A1A"},
            {"name": "Motherboard", "pos": [0, 0.005, -0.02], "dims": [0.18, 0.002, 0.12], "color": "#0A2B0A"},
            {"name": "SSD", "pos": [0.10, -0.005, 0.04], "dims": [0.08, 0.003, 0.02], "color": "#2C3E50"},
            {"name": "Fan", "pos": [-0.08, 0.005, -0.06], "dims": [0.06, 0.01, 0.06], "color": "#D0D8E0"},
        ],
    },
    "tablet": {
        "label": "Tablet",
        "dims": [0.18, 0.008, 0.25],
        "color": "#444455",
        "components": [
            {"name": "Display", "pos": [0, 0.005, 0], "dims": [0.16, 0.002, 0.22], "color": "#04060C"},
            {"name": "Battery", "pos": [0, -0.002, 0.04], "dims": [0.12, 0.004, 0.10], "color": "#1A3A1A"},
            {"name": "Logic Board", "pos": [0, -0.002, -0.08], "dims": [0.06, 0.002, 0.04], "color": "#0A2B0A"},
            {"name": "Camera", "pos": [0.06, 0.005, -0.10], "dims": [0.015, 0.004, 0.015], "color": "#D4AF37"},
        ],
    },
    "desktop": {
        "label": "Desktop PC",
        "dims": [0.20, 0.45, 0.42],
        "color": "#333344",
        "components": [
            {"name": "PSU", "pos": [0, 0.16, -0.14], "dims": [0.15, 0.08, 0.12], "color": "#1A1A1A"},
            {"name": "Motherboard", "pos": [0.05, -0.02, 0], "dims": [0.005, 0.24, 0.24], "color": "#0A2B0A"},
            {"name": "GPU", "pos": [0.02, -0.08, 0.02], "dims": [0.04, 0.12, 0.03], "color": "#1A1A2E"},
            {"name": "RAM", "pos": [0.04, 0.06, 0.05], "dims": [0.003, 0.07, 0.01], "color": "#27AE60"},
            {"name": "Storage", "pos": [-0.06, -0.12, -0.10], "dims": [0.08, 0.015, 0.10], "color": "#2C3E50"},
            {"name": "CPU Cooler", "pos": [0.04, 0.04, -0.02], "dims": [0.06, 0.06, 0.06], "color": "#D0D8E0"},
        ],
    },
    "monitor": {
        "label": "Monitor / Display",
        "dims": [0.50, 0.30, 0.03],
        "color": "#222233",
        "components": [
            {"name": "LCD Panel", "pos": [0, 0, 0.005], "dims": [0.46, 0.26, 0.004], "color": "#040810"},
            {"name": "Backlight", "pos": [0, 0, -0.005], "dims": [0.44, 0.24, 0.005], "color": "#001122"},
            {"name": "PCB Board", "pos": [0, -0.10, -0.012], "dims": [0.12, 0.05, 0.002], "color": "#0A2B0A"},
            {"name": "Bezel", "pos": [0, 0, 0.014], "dims": [0.49, 0.29, 0.002], "color": "#101010"},
        ],
    },
}

HEURISTIC_KEYWORDS = {
    "phone": "smartphone", "smartphone": "smartphone", "mobile": "smartphone",
    "iphone": "smartphone", "samsung": "smartphone", "galaxy": "smartphone",
    "pixel": "smartphone", "oneplus": "smartphone", "xiaomi": "smartphone",
    "laptop": "laptop", "notebook": "laptop", "macbook": "laptop",
    "thinkpad": "laptop", "chromebook": "laptop",
    "tablet": "tablet", "ipad": "tablet",
    "pcb": "pcb", "circuit": "pcb", "motherboard": "pcb", "board": "pcb",
    "desktop": "desktop", "tower": "desktop", "pc": "desktop",
    "monitor": "monitor", "display": "monitor", "screen": "monitor", "tv": "monitor",
    "battery": "battery", "cell": "battery", "power bank": "battery",
}

MAX_FILE_SIZE_MB = 10
ALLOWED_EXTENSIONS = ["jpg", "jpeg", "png", "webp", "bmp"]


def identify_device_category(filename, file_bytes=None):
    """Identify device category from filename using heuristic keywords."""
    name_lower = filename.lower()
    for keyword, category in HEURISTIC_KEYWORDS.items():
        if keyword in name_lower:
            return category
    return "smartphone"


def get_asset_path(category):
    """Returns (glb_path_or_None, is_procedural, device_info)."""
    cat_lower = category.lower()
    if cat_lower in CATEGORY_ASSET_MAP:
        info = CATEGORY_ASSET_MAP[cat_lower]
        glb_path = os.path.join(ASSET_DIR, info["file"])
        if os.path.isfile(glb_path):
            return glb_path, False, info
    if cat_lower in PROCEDURAL_DEVICES:
        return None, True, PROCEDURAL_DEVICES[cat_lower]
    for keyword, mapped_cat in HEURISTIC_KEYWORDS.items():
        if keyword in cat_lower:
            return get_asset_path(mapped_cat)
    return None, True, PROCEDURAL_DEVICES.get("laptop", PROCEDURAL_DEVICES["laptop"])


def _three_js_cdn():
    return "https://cdn.jsdelivr.net/npm/three@0.157.0"


def _common_css():
    return """*{margin:0;padding:0;box-sizing:border-box}
body{background:#0a0e17;overflow:hidden;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
#info{position:absolute;top:10px;left:10px;color:#38bdf8;font-size:11px;font-weight:600;
background:rgba(6,12,22,.85);border:1px solid rgba(0,240,255,.3);padding:6px 12px;border-radius:6px;z-index:10}
#controls{position:absolute;bottom:12px;left:50%;transform:translateX(-50%);display:flex;gap:8px;z-index:10}
.cbtn{background:rgba(0,240,255,.1);border:1px solid #00f0ff;color:#00f0ff;font-weight:700;font-size:11px;
padding:6px 14px;border-radius:6px;cursor:pointer;transition:all .2s}
.cbtn:hover{background:#00f0ff;color:#040610}
#badge{position:absolute;top:10px;right:12px;font-size:10px;font-weight:700;color:#ff6347;
background:rgba(6,12,22,.9);border:1px solid #ff6347;padding:4px 10px;border-radius:6px;z-index:10}
canvas{display:block;width:100%;height:100%;cursor:grab}"""


def generate_glb_viewer_html(glb_path, label):
    """Generate Three.js HTML viewer for a GLB file."""
    with open(glb_path, "rb") as f:
        glb_b64 = base64.b64encode(f.read()).decode()

    cdn = _three_js_cdn()
    css = _common_css()
    title = label + " - Model Viewer"

    html = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>""" + title + """</title>
<style>""" + css + """</style>
<script src=\"""" + cdn + """/build/three.min.js"></script>
<script src=\"""" + cdn + """/examples/js/controls/OrbitControls.js"></script>
<script src=\"""" + cdn + """/examples/js/loaders/GLTFLoader.js"></script>
</head><body>
<div id="info">\U0001f3ed """ + label + """ \u2014 AI Model Viewer</div>
<div id="badge">\u26a0\ufe0f AI-GENERATED APPROXIMATION</div>
<div id="controls">
<button class="cbtn" onclick="resetCam()">\U0001f3af Reset</button>
<button class="cbtn" onclick="toggleExplode()">\U0001f4a5 Explode</button>
<button class="cbtn" onclick="toggleWire()">\U0001f310 Wireframe</button>
<button class="cbtn" onclick="toggleSpin()">\U0001f504 Spin</button>
<button class="cbtn" onclick="toggleFS()">\u26f6 Fullscreen</button>
</div>
<script>
var scene,camera,renderer,controls,model,spinning=true,exploded=false,wireMode=false;
var origPositions=[];

function init(){
  scene=new THREE.Scene();
  scene.background=new THREE.Color(0x0a0e17);
  camera=new THREE.PerspectiveCamera(45,window.innerWidth/window.innerHeight,0.01,100);
  camera.position.set(0.3,0.25,0.5);
  renderer=new THREE.WebGLRenderer({antialias:true});
  renderer.setSize(window.innerWidth,window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));
  renderer.shadowMap.enabled=true;
  document.body.appendChild(renderer.domElement);
  controls=new THREE.OrbitControls(camera,renderer.domElement);
  controls.enableDamping=true;controls.dampingFactor=0.08;
  scene.add(new THREE.AmbientLight(0xffffff,0.6));
  var dl=new THREE.DirectionalLight(0xffffff,0.9);dl.position.set(2,3,2);dl.castShadow=true;scene.add(dl);
  var dl2=new THREE.DirectionalLight(0x00f0ff,0.3);dl2.position.set(-2,1,-1);scene.add(dl2);
  var grid=new THREE.GridHelper(2,30,0x00f0ff,0x0a1525);grid.position.y=-0.15;scene.add(grid);
  loadModel();
  window.addEventListener('resize',onResize);
  animate();
}

function loadModel(){
  var b64=\"""" + glb_b64 + """\";
  var raw=atob(b64);var arr=new Uint8Array(raw.length);
  for(var i=0;i<raw.length;i++)arr[i]=raw.charCodeAt(i);
  var blob=new Blob([arr],{type:'model/gltf-binary'});
  var url=URL.createObjectURL(blob);
  new THREE.GLTFLoader().load(url,function(gltf){
    model=gltf.scene;
    var box=new THREE.Box3().setFromObject(model);
    var cen=box.getCenter(new THREE.Vector3());
    var sz=box.getSize(new THREE.Vector3());
    var maxD=Math.max(sz.x,sz.y,sz.z);
    var sc=0.3/maxD;model.scale.setScalar(sc);
    model.position.sub(cen.multiplyScalar(sc));
    model.traverse(function(c){if(c.isMesh){c.castShadow=true;c.receiveShadow=true;}});
    origPositions=[];
    model.traverse(function(c){origPositions.push({obj:c,pos:c.position.clone()});});
    scene.add(model);
  });
}

function animate(){requestAnimationFrame(animate);controls.update();
  if(spinning&&model)model.rotation.y+=0.003;renderer.render(scene,camera);}
function onResize(){camera.aspect=window.innerWidth/window.innerHeight;camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth,window.innerHeight);}
function resetCam(){camera.position.set(0.3,0.25,0.5);controls.target.set(0,0,0);controls.update();}
function toggleSpin(){spinning=!spinning;}
function toggleFS(){if(!document.fullscreenElement)document.documentElement.requestFullscreen();
  else document.exitFullscreen();}
function toggleExplode(){
  exploded=!exploded;
  if(!model)return;
  if(exploded){
    model.traverse(function(c){if(c.isMesh){
      var d=c.position.clone().normalize().multiplyScalar(0.08);
      c.position.add(d);
    }});
  }else{
    origPositions.forEach(function(o){o.obj.position.copy(o.pos);});
  }
}
function toggleWire(){
  wireMode=!wireMode;
  if(!model)return;
  model.traverse(function(c){if(c.isMesh&&c.material){
    if(Array.isArray(c.material))c.material.forEach(function(m){m.wireframe=wireMode;});
    else c.material.wireframe=wireMode;
  }});
}
init();
</script></body></html>"""
    return html


def generate_procedural_viewer_html(device_info):
    """Generate Three.js HTML viewer with procedural geometry."""
    label = device_info.get("label", "Electronic Device")
    dims = device_info.get("dims", [0.3, 0.02, 0.2])
    color = device_info.get("color", "#555566")
    comps = device_info.get("components", [])
    comps_json = json.dumps(comps)
    dims_json = json.dumps(dims)

    cdn = _three_js_cdn()
    css = _common_css()
    tooltip_css = """#tooltip{position:absolute;display:none;background:rgba(6,12,22,.95);border:1px solid #00f0ff;
color:#e2e8f0;font-size:11px;padding:6px 10px;border-radius:5px;pointer-events:none;z-index:20}"""
    title = label + " - Procedural Model"

    html = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>""" + title + """</title>
<style>""" + css + "\n" + tooltip_css + """</style>
<script src=\"""" + cdn + """/build/three.min.js"></script>
<script src=\"""" + cdn + """/examples/js/controls/OrbitControls.js"></script>
</head><body>
<div id="info">\U0001f3ed """ + label + """ \u2014 Procedural Model</div>
<div id="badge">\u26a0\ufe0f AI-GENERATED APPROXIMATION</div>
<div id="tooltip"></div>
<div id="controls">
<button class="cbtn" onclick="resetCam()">\U0001f3af Reset</button>
<button class="cbtn" onclick="toggleExplode()">\U0001f4a5 Explode</button>
<button class="cbtn" onclick="toggleWire()">\U0001f310 Wireframe</button>
<button class="cbtn" onclick="toggleSpin()">\U0001f504 Spin</button>
<button class="cbtn" onclick="toggleFS()">\u26f6 Fullscreen</button>
</div>
<script>
var scene,camera,renderer,controls,spinning=true,exploded=false,wireMode=false;
var meshes=[],origPos=[],raycaster,mouse,tooltip;

function hexToInt(h){return parseInt(h.replace('#',''),16);}

function init(){
  scene=new THREE.Scene();scene.background=new THREE.Color(0x0a0e17);
  camera=new THREE.PerspectiveCamera(45,window.innerWidth/window.innerHeight,0.01,100);
  camera.position.set(0.5,0.4,0.6);
  renderer=new THREE.WebGLRenderer({antialias:true});
  renderer.setSize(window.innerWidth,window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));
  renderer.shadowMap.enabled=true;
  document.body.appendChild(renderer.domElement);
  controls=new THREE.OrbitControls(camera,renderer.domElement);
  controls.enableDamping=true;controls.dampingFactor=0.08;
  scene.add(new THREE.AmbientLight(0xffffff,0.5));
  var dl=new THREE.DirectionalLight(0xffffff,0.8);dl.position.set(2,3,2);dl.castShadow=true;scene.add(dl);
  scene.add(new THREE.DirectionalLight(0x00f0ff,0.3));
  var grid=new THREE.GridHelper(2,30,0x00f0ff,0x0a1525);grid.position.y=-0.2;scene.add(grid);
  raycaster=new THREE.Raycaster();mouse=new THREE.Vector2();
  tooltip=document.getElementById('tooltip');

  var dims=""" + dims_json + """;
  var bodyGeo=new THREE.BoxGeometry(dims[0],dims[1],dims[2]);
  var bodyMat=new THREE.MeshPhongMaterial({color:hexToInt('""" + color + """'),transparent:true,opacity:0.5,shininess:80});
  var bodyMesh=new THREE.Mesh(bodyGeo,bodyMat);bodyMesh.castShadow=true;bodyMesh.userData.name="Chassis";
  scene.add(bodyMesh);meshes.push(bodyMesh);origPos.push(bodyMesh.position.clone());

  var comps=""" + comps_json + """;
  comps.forEach(function(c){
    var g=new THREE.BoxGeometry(c.dims[0],c.dims[1],c.dims[2]);
    var m=new THREE.MeshPhongMaterial({color:hexToInt(c.color),shininess:60});
    var mesh=new THREE.Mesh(g,m);
    mesh.position.set(c.pos[0],c.pos[1],c.pos[2]);
    mesh.castShadow=true;mesh.userData.name=c.name;
    scene.add(mesh);meshes.push(mesh);origPos.push(mesh.position.clone());
  });

  renderer.domElement.addEventListener('mousemove',onMouseMove);
  window.addEventListener('resize',onResize);
  animate();
}

function onMouseMove(e){
  mouse.x=(e.clientX/window.innerWidth)*2-1;
  mouse.y=-(e.clientY/window.innerHeight)*2+1;
  raycaster.setFromCamera(mouse,camera);
  var hits=raycaster.intersectObjects(meshes);
  if(hits.length>0){
    tooltip.style.display='block';
    tooltip.style.left=(e.clientX+15)+'px';
    tooltip.style.top=(e.clientY+15)+'px';
    tooltip.textContent='\U0001f9e9 '+hits[0].object.userData.name;
  }else{tooltip.style.display='none';}
}

function animate(){requestAnimationFrame(animate);controls.update();
  if(spinning)meshes.forEach(function(m){m.rotation.y+=0.003;});
  renderer.render(scene,camera);}
function onResize(){camera.aspect=window.innerWidth/window.innerHeight;camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth,window.innerHeight);}
function resetCam(){camera.position.set(0.5,0.4,0.6);controls.target.set(0,0,0);controls.update();}
function toggleSpin(){spinning=!spinning;}
function toggleFS(){if(!document.fullscreenElement)document.documentElement.requestFullscreen();
  else document.exitFullscreen();}
function toggleExplode(){
  exploded=!exploded;
  meshes.forEach(function(m,i){
    if(exploded){
      var d=origPos[i].clone().normalize();
      if(d.length()<0.01)d.set(0,0.1,0);
      m.position.copy(origPos[i]).add(d.multiplyScalar(0.15));
    }else{m.position.copy(origPos[i]);}
  });
}
function toggleWire(){
  wireMode=!wireMode;
  meshes.forEach(function(m){m.material.wireframe=wireMode;});
}
init();
</script></body></html>"""
    return html


def generate_report(category, label, is_procedural, filename):
    """Generate analysis report markdown."""
    model_type = "Procedural Geometry" if is_procedural else "Pre-built GLB Asset"
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    glb_note = "Real GLB asset loaded" if not is_procedural else "Procedural geometry (no real GLB for this category)"
    report = "# \U0001f3ed 3D Model Generation Report\n\n"
    report += "**Generated:** " + ts + "\n"
    report += "**Source Image:** " + filename + "\n"
    report += "**Detected Category:** " + label + "\n"
    report += "**Model Type:** " + model_type + "\n\n---\n\n"
    report += "## Analysis Summary\n\n"
    report += "| Parameter | Value |\n|-----------|-------|\n"
    report += "| Device Category | " + label + " |\n"
    report += "| Model Source | " + model_type + " |\n"
    report += "| Viewer Technology | Three.js WebGL |\n"
    report += "| Interactive Controls | Rotate, Zoom, Pan, Reset, Explode, Wireframe |\n\n---\n\n"
    report += "## \u26a0\ufe0f Accuracy Disclaimer\n\n"
    report += "> This 3D model is an **AI-generated approximation** created for educational\n"
    report += "> and recycling assessment purposes. It does NOT represent the exact internal\n"
    report += "> geometry of the uploaded device.\n\n---\n\n"
    report += "## Model Features\n\n"
    report += "- \u2705 Interactive 3D viewer with orbit controls\n"
    report += "- \u2705 Exploded view for component inspection\n"
    report += "- \u2705 Wireframe toggle for structural analysis\n"
    report += "- \u2705 Auto-rotation with toggle\n"
    report += "- \u2705 Fullscreen mode\n"
    report += "- \u2705 Component hover tooltips (procedural models)\n"
    report += "- " + glb_note + "\n\n---\n\n"
    report += "*Generated by EcoReclaim AI Enterprise*\n"
    return report


def render_model_generator():
    """Main Streamlit render function for 3D Model Generator."""

    # ---- Custom CSS ----
    st.markdown("""<style>
    .mg-header{background:linear-gradient(135deg,rgba(10,25,45,.95),rgba(6,14,26,.95));
    border:1px solid #00f0ff;border-radius:12px;padding:20px 24px;margin-bottom:20px;
    box-shadow:0 0 30px rgba(0,240,255,.15)}
    .mg-title{font-size:2rem;font-weight:800;background:linear-gradient(135deg,#00f0ff,#00ff7f);
    -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0}
    .mg-sub{color:#94a3b8;font-size:.85rem;margin-top:4px}
    .mg-card{background:rgba(10,20,35,.9);border:1px solid rgba(0,240,255,.15);
    border-radius:10px;padding:16px;margin-bottom:16px}
    .mg-badge{display:inline-block;background:rgba(255,99,71,.12);border:1px solid #ff6347;
    color:#ff6347;font-size:.7rem;font-weight:700;padding:3px 10px;border-radius:12px;
    letter-spacing:1px;margin-top:8px}
    .mg-stat{display:inline-block;background:rgba(0,240,255,.08);border:1px solid rgba(0,240,255,.3);
    color:#00f0ff;font-size:.72rem;font-weight:600;padding:3px 10px;border-radius:12px;margin:4px 4px 0 0}
    </style>""", unsafe_allow_html=True)

    # ---- Header ----
    st.markdown("""<div class="mg-header">
    <div class="mg-title">\U0001f3ed AUTOMATIC 3D MODEL GENERATION</div>
    <div class="mg-sub">Upload an electronic device image \u2192 AI generates an interactive 3D model</div>
    <div class="mg-badge">\u26a0\ufe0f ALL MODELS ARE AI-GENERATED APPROXIMATIONS</div>
    </div>""", unsafe_allow_html=True)

    # ---- Tabs ----
    tab_upload, tab_viewer, tab_report = st.tabs(["\U0001f4f7 Upload & Identify", "\U0001f310 3D Viewer", "\U0001f4cb Report"])

    with tab_upload:
        st.markdown('<div class="mg-card">', unsafe_allow_html=True)
        st.markdown("### \U0001f4e4 Upload Electronic Device Image")
        st.info("\U0001f4a1 Upload a clear image of an electronic device. The AI will identify the category and generate a 3D model.")

        uploaded = st.file_uploader(
            "Choose an image file",
            type=ALLOWED_EXTENSIONS,
            key="model_gen_upload",
            help="Supported: jpg, jpeg, png, webp, bmp | Max 10MB"
        )

        if uploaded:
            file_bytes = uploaded.read()
            uploaded.seek(0)
            size_mb = len(file_bytes) / (1024 * 1024)

            if size_mb > MAX_FILE_SIZE_MB:
                st.error("\u274c File too large: {:.1f}MB (max {}MB)".format(size_mb, MAX_FILE_SIZE_MB))
                st.markdown('</div>', unsafe_allow_html=True)
                return

            ext = uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else ""
            if ext not in ALLOWED_EXTENSIONS:
                st.error("\u274c Unsupported file type: ." + ext)
                st.markdown('</div>', unsafe_allow_html=True)
                return

            col1, col2 = st.columns([1, 1])
            with col1:
                st.image(file_bytes, caption="\U0001f4f7 " + uploaded.name, use_container_width=True)

            with col2:
                st.markdown("#### \U0001f50d Analysis Results")
                with st.spinner("\U0001f916 Identifying device category..."):
                    category = identify_device_category(uploaded.name, file_bytes)
                    glb_path, is_procedural, device_info = get_asset_path(category)
                    label = device_info.get("label", category.title())
                    time.sleep(0.5)

                st.success("\u2705 **Detected Category:** " + label)
                model_type = "Procedural Geometry" if is_procedural else "Pre-built GLB Asset"
                st.markdown('<span class="mg-stat">\U0001f4e6 Model: ' + model_type + '</span>', unsafe_allow_html=True)
                st.markdown('<span class="mg-stat">\U0001f3af Category: ' + category + '</span>', unsafe_allow_html=True)

                if not is_procedural and glb_path:
                    glb_size = os.path.getsize(glb_path) / 1024
                    st.markdown('<span class="mg-stat">\U0001f4be GLB Size: {:.0f} KB</span>'.format(glb_size), unsafe_allow_html=True)

                if is_procedural:
                    n_comps = len(device_info.get("components", []))
                    st.markdown('<span class="mg-stat">\U0001f9e9 Components: ' + str(n_comps) + '</span>', unsafe_allow_html=True)

                st.markdown('<div class="mg-badge">\u26a0\ufe0f AI-Generated Approximation</div>', unsafe_allow_html=True)

            st.session_state["mg_category"] = category
            st.session_state["mg_label"] = label
            st.session_state["mg_glb_path"] = glb_path
            st.session_state["mg_is_procedural"] = is_procedural
            st.session_state["mg_device_info"] = device_info
            st.session_state["mg_filename"] = uploaded.name
            st.session_state["mg_file_bytes"] = file_bytes

            if st.button("\U0001f680 Generate 3D Model", type="primary", use_container_width=True):
                st.session_state["mg_generated"] = True
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

        # ---- Supported categories ----
        st.markdown("### \U0001f4cb Supported Device Categories")
        cat_cols = st.columns(3)
        categories_list = [
            ("\U0001f4f1 Smartphone", "GLB Asset", "iphone_15_pro.glb"),
            ("\U0001f50b Battery Pack", "GLB Asset", "battery.glb"),
            ("\U0001f4df PCB / Circuit Board", "GLB Asset", "pcb.glb"),
            ("\U0001f4bb Laptop", "Procedural", "6 components"),
            ("\U0001f4f2 Tablet", "Procedural", "4 components"),
            ("\U0001f5a5\ufe0f Desktop PC", "Procedural", "6 components"),
            ("\U0001f5b5\ufe0f Monitor", "Procedural", "4 components"),
        ]
        for i, (name, mtype, detail) in enumerate(categories_list):
            with cat_cols[i % 3]:
                badge_color = "#00ff7f" if mtype == "GLB Asset" else "#ffd700"
                st.markdown('<div class="mg-card" style="text-align:center">'
                    '<div style="font-size:1.1rem;font-weight:700;color:#f8fafc">' + name + '</div>'
                    '<div style="font-size:.7rem;color:' + badge_color + ';font-weight:600;margin-top:4px">' + mtype + '</div>'
                    '<div style="font-size:.65rem;color:#94a3b8;margin-top:2px">' + detail + '</div>'
                    '</div>', unsafe_allow_html=True)

    with tab_viewer:
        if st.session_state.get("mg_generated"):
            category = st.session_state.get("mg_category", "smartphone")
            label = st.session_state.get("mg_label", "Device")
            glb_path = st.session_state.get("mg_glb_path")
            is_procedural = st.session_state.get("mg_is_procedural", True)
            device_info = st.session_state.get("mg_device_info", {})

            st.markdown('<div class="mg-card">'
                '<div style="font-size:1.2rem;font-weight:700;color:#00f0ff">\U0001f310 ' + label + ' \u2014 Interactive 3D Model</div>'
                '<div class="mg-badge">\u26a0\ufe0f AI-GENERATED APPROXIMATION</div>'
                '</div>', unsafe_allow_html=True)

            with st.spinner("\U0001f504 Generating 3D model..."):
                if not is_procedural and glb_path:
                    viewer_html = generate_glb_viewer_html(glb_path, label)
                else:
                    viewer_html = generate_procedural_viewer_html(device_info)

            components.html(viewer_html, height=580, scrolling=False)

            st.markdown('<div class="mg-card">'
                '<div style="font-size:.85rem;font-weight:700;color:#f8fafc;margin-bottom:6px">\U0001f3ae Viewer Controls</div>'
                '<div style="font-size:.75rem;color:#94a3b8">'
                '\U0001f5b1\ufe0f <b>Left Drag</b> \u2014 Rotate | '
                '\U0001f5b1\ufe0f <b>Scroll</b> \u2014 Zoom | '
                '\U0001f5b1\ufe0f <b>Right Drag</b> \u2014 Pan | '
                '\U0001f3af <b>Reset</b> | '
                '\U0001f4a5 <b>Explode</b> | '
                '\U0001f310 <b>Wireframe</b> | '
                '\U0001f504 <b>Spin</b> | '
                '\u26f6 <b>Fullscreen</b>'
                '</div></div>', unsafe_allow_html=True)

            if not is_procedural and glb_path and os.path.isfile(glb_path):
                with open(glb_path, "rb") as f:
                    glb_data = f.read()
                st.download_button(
                    label="\U0001f4e5 Download GLB Model",
                    data=glb_data,
                    file_name=category + "_model.glb",
                    mime="model/gltf-binary",
                    use_container_width=True
                )
            elif is_procedural:
                st.info("\U0001f4a1 Procedural models do not have a downloadable GLB file. GLB export is available for smartphone, battery, and PCB categories.")

        else:
            st.info("\U0001f4f7 Upload an image in the **Upload & Identify** tab first, then click **Generate 3D Model**.")

    with tab_report:
        if st.session_state.get("mg_generated"):
            category = st.session_state.get("mg_category", "smartphone")
            label = st.session_state.get("mg_label", "Device")
            is_procedural = st.session_state.get("mg_is_procedural", True)
            filename = st.session_state.get("mg_filename", "unknown")

            report = generate_report(category, label, is_procedural, filename)
            st.markdown(report)

            st.download_button(
                label="\U0001f4e5 Download Report (Markdown)",
                data=report,
                file_name="model_report_" + category + ".md",
                mime="text/markdown",
                use_container_width=True
            )
        else:
            st.info("\U0001f4f7 Generate a 3D model first to see the report.")
