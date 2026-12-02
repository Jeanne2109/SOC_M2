"""Cree le dashboard Wazuh "SOC Projet 1" (HLD/LLD section 9) par l'API saved_objects du tableau de bord.
Usage : python dashboard-soc.py  (variables d'environnement WAZUH_DASH_USER et WAZUH_DASH_PW)
Reimporter ecrase la version precedente (memes identifiants).
"""
import json, os, ssl, urllib.request, uuid

URL = "https://192.168.56.10"
IDX = "wazuh-alerts-*"
ctx = ssl._create_unverified_context()

def vis(vid, titre, vtype, aggs, params=None, query=""):
    vs = {"title": titre, "type": vtype, "aggs": aggs, "params": params or {}}
    src = {"query": {"query": query, "language": "kuery"}, "filter": [],
           "indexRefName": "kibanaSavedObjectMeta.searchSourceJSON.index"}
    return {"type": "visualization", "id": vid, "attributes": {
        "title": titre, "visState": json.dumps(vs), "uiStateJSON": "{}", "description": "", "version": 1,
        "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps(src)}},
        "references": [{"name": "kibanaSavedObjectMeta.searchSourceJSON.index", "type": "index-pattern", "id": IDX}]}

def count(i="1"): return {"id": i, "enabled": True, "type": "count", "schema": "metric", "params": {}}
def filtres(schema, i="3"):
    f = [("rule.groups:er1", "ER1 IP malveillante"), ("rule.groups:er2", "ER2 Pays a risque"),
         ("rule.groups:er3", "ER3 Malware"), ("rule.groups:er4", "ER4 Scan"), ("rule.groups:er5", "ER5 Deni de service"),
         ("rule.id:100107", "Attaque web"), ("rule.id:(100150 or 100151 or 100152)", "Correlation critique")]
    return {"id": i, "enabled": True, "type": "filters", "schema": schema,
            "params": {"filters": [{"input": {"query": q, "language": "kuery"}, "label": l} for q, l in f]}}
def terms(champ, schema="bucket", taille=10, i="2", label=""):
    return {"id": i, "enabled": True, "type": "terms", "schema": schema,
            "params": {"field": champ, "size": taille, "order": "desc", "orderBy": "1", "customLabel": label,
                       "otherBucket": False, "missingBucket": False}}
TABLE = {"perPage": 10, "showPartialRows": False, "showMetricsAtAllLevels": False, "showTotal": False, "totalFunc": "sum"}

objets = [
    vis("soc-v-chrono", "SOC - Alertes par evenement redoute (chronologie)", "histogram",
        [count(), {"id": "2", "enabled": True, "type": "date_histogram", "schema": "segment",
                   "params": {"field": "timestamp", "interval": "auto", "min_doc_count": 1, "extended_bounds": {}}},
         filtres("group")],
        {"type": "histogram", "addLegend": True, "legendPosition": "right", "addTooltip": True,
         "seriesParams": [{"show": True, "type": "histogram", "mode": "stacked", "data": {"id": "1", "label": "Alertes"},
                           "valueAxis": "ValueAxis-1"}]}),
    vis("soc-v-repartition", "SOC - Repartition par evenement redoute", "pie", [count(), filtres("segment", "2")],
        {"type": "pie", "addLegend": True, "legendPosition": "right", "isDonut": True,
         "labels": {"show": True, "values": True, "truncate": 100}}),
    vis("soc-v-correlation", "SOC - Correlations critiques", "metric", [count()],
        {"metric": {"style": {"fontSize": 48}}}, "rule.id:(100150 or 100151 or 100152)"),
    vis("soc-v-reponses", "SOC - Reponses automatiques declenchees", "metric",
        [count(), {"id": "2", "enabled": True, "type": "filters", "schema": "group", "params": {"filters": [
            {"input": {"query": "rule.id:(100101 or 100102 or 100103 or 100104 or 100105 or 100106 or 100107)", "language": "kuery"},
             "label": "Blocages IP (1 h)"},
            {"input": {"query": "rule.id:100152", "language": "kuery"}, "label": "Isolements (15 min)"}]}}],
        {"metric": {"style": {"fontSize": 40}}}),
    vis("soc-v-top-ip", "SOC - Top 10 des IP sources", "table",
        [count(), terms("data.src_ip", label="IP source")], TABLE, "rule.groups:soc"),
    vis("soc-v-pays", "SOC - Pays d'origine des alertes", "table",
        [count(), terms("GeoLocation.country_name", label="Pays")], TABLE, "rule.groups:soc"),
    vis("soc-v-regles", "SOC - Alertes par regle", "table",
        [count(), terms("rule.id", taille=15, label="Regle"), terms("rule.description", taille=1, i="3", label="Description")],
        TABLE, "rule.groups:soc"),
    vis("soc-v-collecte", "SOC - Sante de la collecte (par agent)", "table",
        [count(), terms("agent.name", label="Agent"),
         {"id": "3", "enabled": True, "type": "max", "schema": "metric", "params": {"field": "timestamp", "customLabel": "Dernier evenement"}}],
        TABLE),
]
grille = [("soc-v-chrono", 0, 0, 32, 14), ("soc-v-repartition", 32, 0, 16, 14),
          # Hauteur 12 : a 9, la 3e ligne du tableau de collecte (opnsense) etait masquee (constate le 02/12)
          ("soc-v-correlation", 0, 14, 12, 12), ("soc-v-reponses", 12, 14, 14, 12), ("soc-v-collecte", 26, 14, 22, 12),
          ("soc-v-top-ip", 0, 26, 14, 15), ("soc-v-pays", 14, 26, 14, 15), ("soc-v-regles", 28, 26, 20, 15)]
panneaux, refs = [], []
for n, (vid, x, y, w, h) in enumerate(grille):
    panneaux.append({"version": "2.19.0", "gridData": {"x": x, "y": y, "w": w, "h": h, "i": str(n + 1)},
                     "panelIndex": str(n + 1), "embeddableConfig": {}, "panelRefName": f"panel_{n}"})
    refs.append({"name": f"panel_{n}", "type": "visualization", "id": vid})
objets.append({"type": "dashboard", "id": "soc-projet-1", "attributes": {
    "title": "SOC Projet 1", "description": "Suivi des evenements redoutes ER1 a ER5, attaques web, correlations et reponses automatiques",
    "panelsJSON": json.dumps(panneaux), "optionsJSON": json.dumps({"useMargins": True, "hidePanelTitles": False}),
    "timeRestore": True, "timeFrom": "now-7d", "timeTo": "now", "refreshInterval": {"pause": True, "value": 0},
    "version": 1, "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({"query": {"query": "", "language": "kuery"}, "filter": []})}},
    "references": refs})

limite = "----soc" + uuid.uuid4().hex
ndjson = "\n".join(json.dumps(o) for o in objets) + "\n"
corps = (f"--{limite}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"soc.ndjson\"\r\n"
         f"Content-Type: application/ndjson\r\n\r\n{ndjson}\r\n--{limite}--\r\n").encode()
import base64
auth = base64.b64encode(f"{os.environ['WAZUH_DASH_USER']}:{os.environ['WAZUH_DASH_PW']}".encode()).decode()
req = urllib.request.Request(URL + "/api/saved_objects/_import?overwrite=true", data=corps, method="POST", headers={
    "Authorization": "Basic " + auth, "osd-xsrf": "true", "Content-Type": f"multipart/form-data; boundary={limite}"})
rep = json.load(urllib.request.urlopen(req, context=ctx))
print("succes :", rep.get("success"), "| objets :", rep.get("successCount"), "| erreurs :", rep.get("errors"))
print("Dashboard :", URL + "/app/dashboards#/view/soc-projet-1")
