from flask import Flask, redirect, url_for, render_template_string, request, jsonify
import requests
import threading
import time

app = Flask(__name__)

feux_controles = []


class ControleurFeu:
    def __init__(self, ip, identifiant):
        self.ip = ip
        if not self.ip.startswith("http"):
            self.ip = f"http://{self.ip}:5000"

        self.id = identifiant
        self.mode = "ARRÊT"
        self.thread = None

        self.CODE_ROUGE = "1"
        self.CODE_VERT = "3"
        self.CODE_JAUNE = "2"

    def cycle_automatique(self, t_rouge, t_jaune, t_vert):
        while self.mode == "AUTOMATIQUE":
            try:
                requests.get(f"{self.ip}/immediate/red", timeout=0.5)
                for _ in range(t_rouge * 2):
                    if self.mode != "AUTOMATIQUE":
                        return
                    time.sleep(0.5)

                requests.get(f"{self.ip}/immediate/green", timeout=0.5)
                for _ in range(t_vert * 2):
                    if self.mode != "AUTOMATIQUE":
                        return
                    time.sleep(0.5)

                requests.get(f"{self.ip}/immediate/yellow", timeout=0.5)
                for _ in range(t_jaune * 2):
                    if self.mode != "AUTOMATIQUE":
                        return
                    time.sleep(0.5)

            except Exception:
                print(f"Erreur de connexion - Feu ID {self.id}")
                break

    def obtenir_etat(self):
        try:
            r = requests.get(f"{self.ip}/status", timeout=0.3)
            code = r.text.strip()

            if code == self.CODE_ROUGE:
                return "RED"
            if code == self.CODE_VERT:
                return "GREEN"
            if code == self.CODE_JAUNE:
                return "YELLOW"

            s = code.lower()
            if "red" in s:
                return "RED"
            if "green" in s:
                return "GREEN"
            if "yellow" in s:
                return "YELLOW"

            return "OFF"
        except:
            return "OFFLINE"

    def mode_manuel(self, couleur):
        self.mode = "MANUEL"
        time.sleep(0.1)
        try:
            requests.get(f"{self.ip}/immediate/{couleur}", timeout=0.5)
        except:
            pass

    def mode_automatique(self, r, j, v):
        self.mode = "ARRÊT"
        time.sleep(0.2)
        self.mode = "AUTOMATIQUE"
        self.thread = threading.Thread(target=self.cycle_automatique, args=(r, j, v))
        self.thread.daemon = True
        self.thread.start()

    def arreter(self):
        self.mode = "ARRÊT"
        time.sleep(0.1)
        try:
            requests.get(f"{self.ip}/immediate/off", timeout=0.5)
        except:
            pass


HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Système Industriel de Contrôle des Feux</title>

<style>
body {
    margin:0;
    font-family: Arial, sans-serif;
    background:#f4f6f9;
}

header {
    background:white;
    padding:20px;
    border-bottom:1px solid #ddd;
    display:flex;
    justify-content:space-between;
    align-items:center;
}

h1 {
    margin:0;
    font-size:18px;
}

form input {
    padding:8px;
    border-radius:6px;
    border:1px solid #ccc;
}

form button {
    padding:8px 12px;
    border-radius:6px;
    border:none;
    background:#0b5fff;
    color:white;
    font-weight:bold;
    cursor:pointer;
}

table {
    width:100%;
    border-collapse:collapse;
    margin-top:20px;
    background:white;
}

th, td {
    padding:12px;
    border-bottom:1px solid #ddd;
    text-align:left;
}

.mode {
    font-weight:bold;
}

.lamp {
    width:18px;
    height:18px;
    border-radius:50%;
    background:#ccc;
    display:inline-block;
    margin-right:6px;
}

.red.on { background:red; }
.yellow.on { background:orange; }
.green.on { background:green; }

button {
    padding:6px 10px;
    border-radius:6px;
    border:1px solid #ccc;
    cursor:pointer;
    font-size:12px;
    font-weight:bold;
}
</style>
</head>

<body>

<header>
    <h1>Supervision Industrielle des Feux de Circulation</h1>
    <form action="/add_light" method="POST">
        <input type="text" name="ip" placeholder="Ex: 192.168.2.XXX" required>
        <button>Ajouter un feu</button>
    </form>
</header>

<table>
<thead>
<tr>
    <th>ID</th>
    <th>Adresse IP</th>
    <th>Mode</th>
    <th>État</th>
    <th>Commandes</th>
</tr>
</thead>
<tbody>
{% for light in lights %}
<tr>
    <td>#{{ light.id }}</td>
    <td>{{ light.ip }}</td>
    <td class="mode" id="mode-{{ light.id }}">{{ light.mode }}</td>
    <td>
        <span id="red-{{ light.id }}" class="lamp red"></span>
        <span id="yellow-{{ light.id }}" class="lamp yellow"></span>
        <span id="green-{{ light.id }}" class="lamp green"></span>
    </td>
    <td>
        <a href="/control/{{ light.id }}/manual/red"><button>Rouge</button></a>
        <a href="/control/{{ light.id }}/manual/yellow"><button>Jaune</button></a>
        <a href="/control/{{ light.id }}/manual/green"><button>Vert</button></a>
        <a href="/control/{{ light.id }}/auto"><button>Automatique</button></a>
        <a href="/control/{{ light.id }}/off"><button>Arrêt</button></a>
    </td>
</tr>
{% endfor %}
</tbody>
</table>

<script>
function updateAll() {
    fetch('/get_all_status')
    .then(r => r.json())
    .then(data => {
        data.forEach(light => {
            document.getElementById("mode-" + light.id).innerText = light.mode;

            let r = document.getElementById("red-" + light.id);
            let j = document.getElementById("yellow-" + light.id);
            let v = document.getElementById("green-" + light.id);

            r.classList.remove("on");
            j.classList.remove("on");
            v.classList.remove("on");

            if (light.active === "RED") r.classList.add("on");
            if (light.active === "YELLOW") j.classList.add("on");
            if (light.active === "GREEN") v.classList.add("on");
        });
    });
}
setInterval(updateAll, 500);
</script>

</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML, lights=feux_controles)


@app.route("/add_light", methods=["POST"])
def add_light():
    ip = request.form["ip"]
    nouvel_id = len(feux_controles)
    feu = ControleurFeu(ip, nouvel_id)
    feux_controles.append(feu)
    return redirect(url_for("index"))


@app.route("/control/<int:lid>/manual/<color>")
def manuel(lid, color):
    if lid < len(feux_controles):
        feux_controles[lid].mode_manuel(color)
    return redirect(url_for("index"))


@app.route("/control/<int:lid>/auto")
def automatique(lid):
    if lid < len(feux_controles):
        feux_controles[lid].mode_automatique(5, 2, 5)
    return redirect(url_for("index"))


@app.route("/control/<int:lid>/off")
def arret(lid):
    if lid < len(feux_controles):
        feux_controles[lid].arreter()
    return redirect(url_for("index"))


@app.route("/get_all_status")
def get_all_status():
    data = []
    for feu in feux_controles:
        etat = feu.obtenir_etat()
        data.append({
            "id": feu.id,
            "mode": feu.mode,
            "active": etat
        })
    return jsonify(data)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
