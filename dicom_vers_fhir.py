"""Crée dans HAPI FHIR un Patient et une ImagingStudy pour chaque étude d'Orthanc.

Le script peut être relancé sans risque : il ne crée jamais de doublon.
"""

import os

import requests

# --- Réglages -----------------------------------------------------------
# os.environ.get lit une variable d'environnement, ou prend la valeur par défaut.
ORTHANC = os.environ.get("ORTHANC_URL", "http://localhost:8042")
FHIR = os.environ.get("FHIR_URL", "http://localhost:8080/fhir")
CONNEXION = (
    os.environ.get("ORTHANC_USER", "orthanc"),
    os.environ.get("ORTHANC_PASSWORD", "orthanc"),
)

SYSTEME_PATIENT = "urn:biomed-it:dicom-patient-id"
SYSTEME_ETUDE = "urn:dicom:uid"
SEXES = {"M": "male", "F": "female", "O": "other"}


def lire_orthanc(chemin):
    """Demande une information à Orthanc (GET)."""
    reponse = requests.get(ORTHANC + chemin, auth=CONNEXION, timeout=30)
    reponse.raise_for_status()  # arrête le script si Orthanc renvoie une erreur
    return reponse.json()


def creer_si_absent(ressource):
    """Crée la ressource dans HAPI, sauf si son identifiant existe déjà."""
    identifiant = ressource["identifier"][0]
    entetes = {
        "Content-Type": "application/fhir+json",
        "Prefer": "return=representation",
        # C'est cette ligne qui évite les doublons :
        "If-None-Exist": f"identifier={identifiant['system']}|{identifiant['value']}",
    }
    url = f"{FHIR}/{ressource['resourceType']}"
    reponse = requests.post(url, json=ressource, headers=entetes, timeout=30)
    reponse.raise_for_status()

    # 201 = créé à l'instant, 200 = existait déjà
    etat = "créé" if reponse.status_code == 201 else "existe déjà"
    numero = reponse.json()["id"]
    print(f"  {ressource['resourceType']}/{numero} : {etat}")
    return numero


def convertir_date(date_dicom):
    """20140205 (DICOM) devient 2014-02-05 (FHIR). None si la date est absente."""
    if len(date_dicom) == 8 and date_dicom.isdigit():
        return f"{date_dicom[:4]}-{date_dicom[4:6]}-{date_dicom[6:]}"
    return None


def fabriquer_patient(tags):
    """Traduit les tags DICOM du patient en ressource FHIR Patient."""
    patient = {
        "resourceType": "Patient",
        "identifier": [{"system": SYSTEME_PATIENT, "value": tags["PatientID"]}],
        "gender": SEXES.get(tags.get("PatientSex", ""), "unknown"),
    }
    naissance = convertir_date(tags.get("PatientBirthDate", ""))
    if naissance:
        patient["birthDate"] = naissance
    return patient


def fabriquer_serie(serie):
    """Traduit une série d'Orthanc en série FHIR."""
    tags = serie["MainDicomTags"]
    resultat = {
        "uid": tags["SeriesInstanceUID"],
        "modality": {
            "system": "http://dicom.nema.org/resources/ontology/DCM",
            "code": tags.get("Modality") or "OT",  # OT = "other"
        },
        "numberOfInstances": len(serie["Instances"]),
    }
    if tags.get("SeriesDescription"):
        resultat["description"] = tags["SeriesDescription"]
    return resultat


def fabriquer_etude(tags, series, numero_patient):
    """Traduit une étude d'Orthanc en ressource FHIR ImagingStudy."""
    etude = {
        "resourceType": "ImagingStudy",
        "identifier": [
            {"system": SYSTEME_ETUDE, "value": "urn:oid:" + tags["StudyInstanceUID"]}
        ],
        "status": "available",
        "subject": {"reference": f"Patient/{numero_patient}"},
        "numberOfSeries": len(series),
        "numberOfInstances": sum(serie["numberOfInstances"] for serie in series),
        "series": series,
    }
    date = convertir_date(tags.get("StudyDate", ""))
    if date:
        etude["started"] = date
    if tags.get("StudyDescription"):
        etude["description"] = tags["StudyDescription"]
    return etude


def main():
    etudes = lire_orthanc("/studies")
    print(f"{len(etudes)} étude(s) trouvée(s) dans Orthanc")

    for id_orthanc in etudes:
        etude = lire_orthanc(f"/studies/{id_orthanc}")
        tags_patient = etude["PatientMainDicomTags"]
        print(f"\nPatient DICOM : {tags_patient.get('PatientID') or '(vide)'}")

        # Sans PatientID, impossible de savoir à qui appartient l'étude.
        if not tags_patient.get("PatientID"):
            print("  ignorée : pas de PatientID")
            continue

        numero_patient = creer_si_absent(fabriquer_patient(tags_patient))
        series = [fabriquer_serie(lire_orthanc(f"/series/{s}")) for s in etude["Series"]]
        creer_si_absent(fabriquer_etude(etude["MainDicomTags"], series, numero_patient))


if __name__ == "__main__":
    main()
