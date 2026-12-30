# Biomed × IT : plateforme d'imagerie médicale sécurisée

[![CI](https://github.com/guillaume-mathys/biomed-it/actions/workflows/ci.yml/badge.svg)](https://github.com/guillaume-mathys/biomed-it/actions/workflows/ci.yml)

Une petite plateforme d'imagerie médicale, comme on en trouve dans un hôpital, installée sur mon propre serveur Linux. Elle stocke des images DICOM, les relie à des dossiers patients au format FHIR, vérifie sa propre sécurité à chaque modification et m'avertit quand un service tombe en panne.

> **Données :** uniquement des données de test. L'image utilisée est une lame de pathologie publique et anonymisée (collection TCGA-BRCA de l'[Imaging Data Commons](https://portal.imaging.datacommons.cancer.gov/)). Rien ne permet d'identifier un patient.

## Pourquoi ce projet

Je suis ingénieur biomédical en Belgique et je me reconvertis vers l'informatique hospitalière. J'ai travaillé plusieurs années à l'hôpital, du côté des appareils médicaux. Ce projet me fait passer de l'autre côté : les serveurs, les échanges de données et la sécurité.

Il couvre deux domaines :

- **l'interopérabilité** : faire communiquer les systèmes de l'hôpital grâce aux standards DICOM et FHIR ;
- **le DevOps** : installer, vérifier et surveiller ces systèmes de façon automatique.

## Architecture

```mermaid
flowchart LR
    U[Utilisateur] -->|HTTPS + mot de passe| C[Caddy]
    U -->|mot de passe| O[Orthanc<br/>images DICOM]
    C --> H[HAPI FHIR<br/>dossiers patients]
    O --> S[Script Python<br/>DICOM vers FHIR]
    S --> H
    B[Blackbox] -.teste.-> O
    B -.teste.-> H
    B -.teste.-> C
    N[node-exporter<br/>processeur, mémoire, disque] --> P[Prometheus]
    B --> P
    P --> G[Grafana]
    G -->|alerte| D[Discord]
```

| Outil | Rôle | Équivalent à l'hôpital |
|---|---|---|
| Orthanc | Stocke et affiche les images DICOM | Le PACS |
| HAPI FHIR | Stocke les fiches patients et les examens | Le serveur d'échange de données |
| Caddy | Ajoute HTTPS et un mot de passe devant HAPI | La porte d'entrée sécurisée |
| Prometheus, node-exporter, Blackbox | Mesurent l'état du serveur et testent les services | La surveillance technique |
| Grafana | Affiche les mesures et envoie les alertes | L'écran de l'équipe informatique |
| GitHub Actions, Trivy | Vérifient le projet à chaque modification | Le contrôle avant mise en service |

## Ce qui fonctionne aujourd'hui

**Interopérabilité**

- Une lame de pathologie numérique est stockée dans Orthanc et s'affiche dans le navigateur.
- Le script [`dicom_vers_fhir.py`](dicom_vers_fhir.py) lit les examens dans Orthanc, puis crée les fiches `Patient` et `ImagingStudy` dans HAPI FHIR.
- Le script peut être relancé sans créer de doublon.

**Sécurité**

- HAPI FHIR est accessible depuis le réseau uniquement en HTTPS, avec un mot de passe.
- Les mots de passe sont dans un fichier `.env`, qui n'est jamais envoyé sur GitHub.
- La version de chaque image Docker est fixée par son empreinte (`sha256`), pour savoir exactement ce qui est installé.
- Trivy cherche les failles connues dans toutes les images. Une faille critique qui a un correctif bloque la vérification.
- Les exceptions sont écrites dans [`.trivyignore`](.trivyignore), avec une date limite.

**Surveillance**

- Grafana affiche l'état du serveur : processeur, mémoire, disque.
- Orthanc, HAPI FHIR et Caddy sont testés toutes les 15 secondes.
- Si l'un d'eux ne répond plus pendant une minute, une alerte part sur Discord.

## Comment je l'ai testé

J'ai provoqué des pannes pour vérifier que les protections marchent vraiment.

| Test | Résultat |
|---|---|
| Casser volontairement `docker-compose.yml` | La vérification GitHub passe au rouge |
| Retirer une faille de la liste des exceptions | Trivy bloque la vérification |
| Appeler HAPI FHIR sans mot de passe | Accès refusé (erreur 401) |
| Arrêter Orthanc | L'alerte arrive sur Discord |
| Supprimer puis recréer les conteneurs | Les données sont conservées |

## Limites connues

- Orthanc est protégé par un mot de passe, mais pas encore par HTTPS.
- Le certificat HTTPS est créé par Caddy lui-même : le navigateur affiche donc un avertissement.
- Le tableau de bord et l'alerte Grafana sont réglés à la main. Ils ne sont pas encore dans ce dépôt.
- L'adresse IP du serveur et un chemin de dossier sont écrits en dur dans la configuration.
- La plateforme reste sur mon réseau local. Elle n'est pas prévue pour de vrais patients.

## Prochaines étapes

- [ ] Déployer la plateforme sur Microsoft Azure avec Terraform, avec une alerte de budget
- [ ] Ranger les mots de passe dans Azure Key Vault
- [ ] Ajouter HTTPS devant Orthanc
- [ ] Mettre la configuration de Grafana dans le dépôt

## Installer le projet

Il faut un serveur Linux avec Docker et Docker Compose.

1. Récupérer le projet :

   ```bash
   git clone https://github.com/guillaume-mathys/biomed-it.git
   cd biomed-it
   ```

2. Créer un fichier `.env` avec ses propres mots de passe :

   ```
   ORTHANC_PASSWORD=à_remplacer
   HAPI_PASSWORD=à_remplacer
   GRAFANA_PASSWORD=à_remplacer
   ```

3. Remplacer `192.168.1.39` par l'adresse de son serveur dans `Caddyfile`, et `/home/guillaume/orthanc-db` par son propre dossier dans `docker-compose.yml`.

4. Démarrer :

   ```bash
   docker compose up -d
   ```

Orthanc répond ensuite sur `http://ADRESSE_DU_SERVEUR:8042` et HAPI FHIR sur `https://ADRESSE_DU_SERVEUR:8443/fhir`. Prometheus et Grafana sont accessibles uniquement depuis le serveur lui-même.

## Méthode de travail

J'ai réalisé ce projet avec l'aide d'un assistant IA. Mon objectif est de savoir lire un script ou un journal d'erreurs, comprendre les choix techniques et vérifier chaque résultat par un test.

---

**Guillaume Mathys**, ingénieur biomédical, en reconversion vers l'informatique hospitalière (Belgique)
