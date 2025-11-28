# TCPMapping - Configuration MetaPixel

Outil de configuration en ligne de commande pour les dispositifs MetaPixel via TCP/IP.

## Description

TCPMapping est un script Python qui permet de détecter, connecter et configurer des dispositifs MetaPixel sur un réseau local. Il offre une interface en ligne de commande interactive pour gérer la configuration des pixels, la luminosité, le framerate, le gamma et le mapping des pixels.

## Fonctionnalités principales 

- **Activation UDP** : Activation des MetaPixels via broadcast UDP
- **Scan réseau** : Détection automatique des MetaPixels sur le réseau local
- **Configuration TCP** : Connexion et configuration via TCP/IP
- **Mapping des pixels** : Configuration de la position de chaque pixel dans la matrice
- **Configuration en batch** : Application automatique de paramètres à plusieurs MetaPixels
- **Test visuel** : Test des pixels avec affichage séquentiel en rouge/violet

## Prérequis

- Python 3.x
- Accès réseau aux MetaPixels (même sous-réseau)
- Port TCP 441 ouvert pour la communication
- Port UDP 37020 pour le broadcast

## Installation

Aucune installation spéciale requise. Le script utilise uniquement les bibliothèques standard de Python (`socket`, `time`).

```bash
python TCPMapping.py
```

## Utilisation

### Démarrage

Lancez le script et utilisez la commande `help` pour voir toutes les commandes disponibles :

```bash
python TCPMapping.py
>>> help
```

### Workflow typique

#### 1. Activation des MetaPixels

Avant de scanner le réseau, activez les MetaPixels en mode configuration :

```
>>> activer
```

Cette commande envoie des paquets UDP broadcast pour activer les MetaPixels. Attendez 2 secondes après l'activation avant de continuer. 
Les pixels doivent s'étéindre lorsqu'ils sont activés.

#### 2. Scan du réseau

Scannez le réseau pour trouver les MetaPixels disponibles :
Vous obtiendrez toutes les adresses IP des métapixels connectés et activés sur le réseau.

```
>>> scan
```

Par défaut, le scan recherche sur le sous-réseau `192.168.10.1` à `192.168.10.254`. Vous pouvez personnaliser la plage :

```
>>> scan 192.168.10 1 60
```

Les IPs trouvées sont sauvegardées dans `scanned_ips.txt` pour les commandes batch.

#### 3. Connexion à un MetaPixel

Connectez-vous à un MetaPixel spécifique :

```
>>> confd 192.168.10.42
```

Une fois connecté, le prompt affiche l'IP du MetaPixel connecté.

#### 4. Configuration des pixels

##### Affichage de la configuration actuelle

```
>>> lsd
```

##### Mapping d'un pixel

Pour mapper un pixel (associer un pixel physique à une position dans la matrice) :

1. Faites clignoter le pixel pour l'identifier :
   ```
   >>> blink 0
   ```

2. Configurez sa position dans la matrice (0-125) :
   ```
   >>> setc 0
   >>> 42
   ```

##### Mapping automatique de tous les MetaPixels

Pour mapper automatiquement tous les pixels de tous les MetaPixels scannés :

```
>>> mapall
```

Cette commande :
- Se connecte à chaque MetaPixel scanné
- Fait clignoter chaque pixel (0, 1, 2) succésivement
- Demande l'index de chaque pixel
- Sauvegarde automatiquement la configuration

#### 5. Configuration des paramètres

##### Framerate

Configure le framerate au format `1/x` (ex: `1/60` pour 60 FPS) :

```
>>> setf 1/60
```

Valeurs acceptées : dénominateur entre 2 et 240.
Attention !! il faut absolument rentrer une fraction dans le prompt. Autrement le prompt n'acceptera pas votre réponse.

##### Luminosité

Configure la luminosité minimale et maximale (0-254) :

```
>>> setl 5 220
```

Ou uniquement la valeur maximale (le minimum sera 0) :

```
>>> setl 220
```

##### Gamma

Configure la correction gamma (0.1 à 3.0) :

```
>>> setg 2.2
```

#### 6. Configuration en batch

Appliquez des paramètres à tous les MetaPixels scannés automatiquement :

```
>>> batch setf 1/60 setl 5 220 setg 2.2
```

#### 7. Test visuel

Testez une plage de pixels en les allumant séquentiellement en rouge :
Dans le cas ou vous avez 24 pixels en tout. 

```
>>> test 0 23
```

Les pixels précédents s'allument en violet, le pixel actuel en rouge.

#### 8. Sauvegarde et déconnexion

**Important** : Toujours sauvegarder et fermer la connexion après chaque opération sur un métapixel :

```
>>> sexit
```

Attention !! Lors de l'utilisation des commandes "batch" et "Mappal", le programme ferme et sauvegarde automatiquement chaque connexion.

### Commandes disponibles

| Commande | Description | Exemple |
|----------|-------------|---------|
| `activer` | Active les MetaPixels sur le réseau | `activer` |
| `scan [subnet] [min] [max]` | Scanne les MetaPixels | `scan 192.168.10 1 60` |
| `confd <ip>` | Se connecte à un MetaPixel | `confd 192.168.10.42` |
| `lsd` | Affiche la configuration | `lsd` |
| `blink <0\|1\|2>` | Fait clignoter un pixel | `blink 0` |
| `setc <pixel>` | Configure un pixel | `setc 0` |
| `setf <frametime>` | Configure le framerate | `setf 1/60` |
| `setl <min> <max>` | Configure la luminosité | `setl 5 220` |
| `setg <gamma>` | Configure le gamma | `setg 2.2` |
| `batch <opérations>` | Configuration en batch | `batch setf 1/60 setl 5 220` |
| `mapall` | Mapping automatique | `mapall` |
| `test <start> <end>` | Test visuel des pixels | `test 0 23` |
| `sexit` | Sauvegarde et ferme | `sexit` |
| `help` | Affiche l'aide | `help` |
| `quit` | Quitte le programme | `quit` |

## Paramètres de configuration

### Constantes du script

- `NUMPIX = 125` : Nombre total de pixels dans la matrice, peut être augmenter au besoin. **Si + de 125 pixels, il est nécéssaire de l'augmenter pour activer tous les pixels.**
- `PORT = 441` : Port TCP pour la communication. **Ne change Jamais**
- `MSGWAITTIME = 2` : Timeout pour les messages (secondes) **Ne change Jamais**
- `SCANWAITTIME = 1.5` : Timeout pour le scan TCP (secondes) **Ne change Jamais**

### Formats de valeurs

- **Framerate** : Format `1/x` où x est entre 2 et 240 (ex: `1/60`)
- **Luminosité** : Entiers entre 0 et 254
- **Gamma** : Nombre décimal entre 0.1 et 3.0
- **Index pixel** : Entier entre 0 et 125

## Fichiers générés

- `scanned_ips.txt` : Liste des IPs des MetaPixels trouvés lors du scan (utilisé par `batch` et `mapall`)

## Notes importantes

1. **Toujours utiliser `sexit`** après chaque opération de configuration pour éviter de faire crasher le MetaPixel
2. **Attendre 2 secondes** après `activer` et bien vérifier que tous les pixels sont en noir.
3. **Scanner d'abord** avec `scan` avant d'utiliser `batch` ou `mapall`
4. Chaque MetaPixel gère 3 pixels physiques (0, 1, 2) qui doivent être mappés à des positions dans la matrice globale (0-125)

## Dépannage

### Connexion impossible

- Vérifiez que le MetaPixel est activé avec `activer`
- Attendez 2 secondes après l'activation
- Vérifiez que l'IP est correcte
- Vérifiez que le MetaPixel est en mode configuration

### Aucun MetaPixel trouvé lors du scan

- Vérifiez que vous êtes sur le même sous-réseau
- Vérifiez que les MetaPixels sont activés
- Ajustez la plage de scan si nécessaire

### Erreur de validation

Les commandes valident automatiquement les formats :
- Framerate doit être au format `1/x`
- Luminosité doit être entre 0 et 254
- Gamma doit être entre 0.1 et 3.0

## Architecture

Le script utilise :
- **UDP broadcast** (port 37020) pour l'activation et les tests visuels
- **TCP** (port 441) pour la configuration détaillée
- **Protocole d'identification** : Les MetaPixels s'identifient avec le message `METAPIXEL`
- **Mode configuration** : Envoi du message `CONF` pour activer le mode configuration

## Auteur

Lorris Sahli & Hugo Bijaoui

## Amélioration

- Utilisation de la commande batch avec les trois paramètres d'un coup 

ex : `batch setf 1/60 setg 2.2 setl 0 220`


