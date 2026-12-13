# Application web sécurisée : HTTPS, pare-feu et contrôle d'accès

Mini-projet 4 : déploiement d'une application web avec des mécanismes de sécurité avancés
(chiffrement des communications, cloisonnement réseau, contrôle des accès).

## Architecture

Architecture hybride : les machines (VM) représentent l'infrastructure réseau sécurisée, Docker
héberge les applications. Pour la validation, chaque VM est simulée par un conteneur.

| Rôle visé | Réalisation dans ce dépôt | Réseau |
|---|---|---|
| VM1 : pare-feu (pfSense) | Conteneur `firewall` (Alpine + iptables) | DMZ 10.0.1.2 et LAN-DB 10.0.2.2 |
| VM2 : serveur Docker | Conteneurs `nginx`, `frontend`, `api` | DMZ 10.0.1.0/24 |
| VM3 : base de données | Conteneur `db` (PostgreSQL 15) | LAN-DB 10.0.2.0/24, sans accès Internet |

```
Internet --443--> [nginx -> frontend / api]   DMZ 10.0.1.0/24
                           | 5432 (seule règle autorisée)
                    [firewall iptables]
                           |
                    [PostgreSQL]              LAN-DB 10.0.2.0/24 (isolé)
```

## Sécurité mise en place

- **HTTPS** : TLS 1.2/1.3 sur Nginx, redirection HTTP vers HTTPS, HSTS, en-têtes X-Frame-Options,
  X-Content-Type-Options et Content-Security-Policy, limitation de débit sur l'API.
- **Pare-feu** : politique par défaut DROP, une seule règle autorisée (API vers PostgreSQL, port 5432),
  redirection du port par DNAT.
- **Isolation de la base** : réseau interne sans Internet, aucun port publié sur la machine hôte.
- **Contrôle d'accès applicatif** : authentification JWT (expiration 30 min), mots de passe hachés
  avec bcrypt, rôles `user` / `admin` (401 sans token, 403 si le rôle est insuffisant).
- **Conteneur API non-root**, secrets dans `.env` (non versionné).

## Prérequis

- Docker Desktop (Compose v2)
- OpenSSL (fourni avec Git for Windows : `C:\Program Files\Git\usr\bin\openssl.exe`)

## Installation

```bash
git clone https://github.com/Meryem2005/secure-web-app.git
cd [depot]
```

1. Créer le fichier d'environnement :
   - Windows : `copy .env.example .env`
   - Linux/Mac : `cp .env.example .env`

   Modifier `DB_PASSWORD` et `JWT_SECRET`.

2. Générer le certificat auto-signé (une seule ligne) :

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout nginx/certs/server.key -out nginx/certs/server.crt -subj "/C=MA/ST=Oriental/L=Berkane/O=ENIAD/CN=localhost"
```

   Sous Windows avec l'OpenSSL de Git : définir d'abord `set MSYS_NO_PATHCONV=1` et utiliser
   les chemins avec `\`.

## Exécution

```bash
docker compose up -d --build
docker compose ps
```

Ouvrir https://localhost (accepter l'avertissement du certificat auto-signé).

## Vérifications de sécurité

```bash
curl -I http://localhost                       # 301 vers HTTPS
curl -kI https://localhost                     # 200 + en-têtes de sécurité
curl -k -i https://localhost/api/me            # 401 sans token
docker port <projet>-db-1                      # aucune sortie : base non exposée
docker compose exec api python -c "import socket; socket.create_connection(('10.0.2.10',5432),3)"   # échoue (timeout)
docker compose exec api python -c "import socket; socket.create_connection(('10.0.1.2',5432),3); print('OK via firewall')"
docker compose exec db wget -T 3 -qO- http://example.com     # échoue : pas d'Internet
docker compose exec firewall iptables-legacy -L FORWARD -v -n
```

Pour promouvoir un utilisateur en administrateur :

```bash
docker compose exec db psql -U appuser -d appdb -c "UPDATE users SET role='admin' WHERE username='NOM';"
```

## Structure du projet

```
.
├── docker-compose.yml
├── .env.example
├── api/            # FastAPI : JWT, rôles, bcrypt
├── frontend/       # page de démonstration
├── nginx/          # reverse proxy HTTPS (certs/ non versionné)
├── firewall/       # conteneur pare-feu iptables
└── db/init.sql     # table users
```

## Limites et déploiement cible

- Le certificat est auto-signé (Let's Encrypt en production avec un nom de domaine).
- En production : pfSense sur VM1, trois VM cloud (AWS : VPC avec sous-réseaux public/privé,
  Security Groups, IAM avec MFA et moindre privilège). Les règles du conteneur `firewall`
  se transposent directement en règles pfSense et Security Groups.

## Équipe

AIT SEKKOU Aicha, BADDOU Meryem : encadrant : Mohamed Fartitchou
