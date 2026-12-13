#!/bin/sh
set -e
IPT=iptables-legacy

$IPT -F
$IPT -t nat -F

# Politique par defaut : tout refuser en transit
$IPT -P FORWARD DROP

# Reponses des connexions deja autorisees
$IPT -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Seule regle autorisee : API (DMZ) -> PostgreSQL (LAN-DB), port 5432
$IPT -A FORWARD -s 10.0.1.10 -d 10.0.2.10 -p tcp --dport 5432 -j ACCEPT

# Redirection du port 5432 du firewall vers la base de donnees
$IPT -t nat -A PREROUTING -s 10.0.1.10 -p tcp --dport 5432 -j DNAT --to-destination 10.0.2.10:5432
$IPT -t nat -A POSTROUTING -d 10.0.2.10 -p tcp --dport 5432 -j MASQUERADE

echo "=== Regles du firewall ==="
$IPT -L FORWARD -v -n
$IPT -t nat -L -v -n
exec tail -f /dev/null