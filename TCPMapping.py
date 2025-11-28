import socket
import time

# Constants
IDMessage = b'METAPIXEL'  # Identification message expected from MetaPixel
confMessage = b'CONF'     # Message sent to MetaPixel to indicate configuration mode
NUMPIX = 125              # Nombre de pixels en tout.
PORT = 441              # TCP port for MetaPixel communication
MSGWAITTIME = 2           # Message wait timeout
# Scan tuning
SCANWAITTIME = 1.5        # TCP connect timeout per IP during scan (seconds)

# Global variables
running = True
connexion = False
connexionIP = ''
connexionSocket = None
prefix = '>>> '
pixel_config = {}  # Dictionary to store pixel configurations
IPsDisponibles = []

def getIP():
    """Get local machine IP address"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    s.close()
    return ip

def loadingBar(adv, size=20):
    """Create a visual progress bar"""
    bar = '['
    for i in range(size):
        if i/size <= adv:
            bar += '#'
        else:
            bar += '.'
    bar += ']'
    return bar

def deleteLine(erase=True):
    """Clear current line in terminal"""
    if erase:
        print("\033[A                                                    \033[A")
    else:
        print("\033[A\033[A")

def parse_int(value, default):
    try:
        return int(value)
    except Exception:
        return default

def scanIPs(subnet_base='192.168.10', min_ip=1, max_ip=254): #fonction qui scanne les IP disponibles dans le réseau
    """Scan a configurable IP range to find MetaPixel devices in configuration mode.

    - subnet_base: e.g., '192.168.10'
    - min_ip/max_ip: inclusive host range
    Returns a list of IP strings that identified as MetaPixel.
    """
    global PORT
    found = []

    print('\n')
    for host in range(min_ip, max_ip + 1):
        sip = f"{subnet_base}.{host}"

        # Progress bar
        deleteLine()
        deleteLine()
        progress = (host - min_ip) / max(1, (max_ip - min_ip + 1))
        print(loadingBar(progress, size=50), '\n', f'Scanning {sip}')

        # Create socket per attempt
        Sclient = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        Sclient.setblocking(1)
        Sclient.settimeout(SCANWAITTIME)

        try:
            Sclient.connect((sip, PORT))
        except TimeoutError:
            Sclient.close()
            deleteLine()
            print('\tconnexion échouée (timeout)')
            continue
        except ConnectionRefusedError:
            Sclient.close()
            deleteLine()
            print('\tconnexion refusée')
            continue
        except OSError as e:
            Sclient.close()
            deleteLine()
            print(f"\terreur socket: {e}")
            continue

        # Connected
        deleteLine()
        print('\tconnexion réussie')
        Sclient.settimeout(MSGWAITTIME)
        try:
            deleteLine()
            print("\ten attente d'identification ...")
            ident = Sclient.recv(10)
        except TimeoutError:
            deleteLine()
            print('\ttimeout identification')
            Sclient.close()
            continue
        except OSError as e:
            deleteLine()
            print(f"\terreur réception: {e}")
            Sclient.close()
            continue

        if ident == IDMessage:
            deleteLine()
            print("\tidentification réussie")
            found.append(sip)
            try:
                Sclient.send(b'SCAN')
            except Exception:
                pass
        else:
            deleteLine()
            print("\tidentification inconnue")
        Sclient.close()

    # Results
    deleteLine()
    deleteLine()
    if found:
        for idx, ip in enumerate(found, start=1):
            print(len(found), " métapixel(s) trouvé(s) sur le réseau :")
            print('\t', idx, '\t', ip)
        
        # Save found IPs to file for setfall command
        try:
            with open('scanned_ips.txt', 'w') as f:
                for ip in found:
                    f.write(ip + '\n')
            print(f"\nIPs sauvegardées dans 'scanned_ips.txt' pour la commande setfall")
        except Exception as e:
            print(f"Erreur lors de la sauvegarde des IPs: {e}")
    else:
        print("Aucun métapixel trouvé sur le réseau.")
    return found

def scan(args): #fonction qui scanne les IP disponibles dans le réseau
    """CLI wrapper: scan [subnet_base] [min_ip] [max_ip]
    Defaults: subnet_base=192.168.10, min_ip=1, max_ip=254
    """
    global IPsDisponibles
    subnet = args[0] if len(args) >= 1 else '192.168.10'
    min_ip = parse_int(args[1], 1) if len(args) >= 2 else 1
    max_ip = parse_int(args[2], 254) if len(args) >= 3 else 254
    if min_ip > max_ip:
        min_ip, max_ip = max_ip, min_ip
    IPsDisponibles = scanIPs(subnet, min_ip, max_ip)

def activer(a): #fonction qui active les MetaPixels sur le réseau (à utiliser avant de scanner les IPs)
    """Broadcast UDP packets to activate MetaPixel devices"""
    global NUMPIX
    
    selfIP = getIP()
    UDPserver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    UDPserver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    UDPserver.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    UDPserver.settimeout(1)
    UDPserver.bind((selfIP, 0))

    # Send pixel data for full range (0-124 pixels) with activation message
    # Each pixel has 3 bytes (RGB), so total = 125 * 3 = 375 bytes
    # Set all pixels to white (255,255,255) to trigger configuration mode
    pixelData = bytearray([255] * (NUMPIX * 3))
    
    print('\n')
    deleteLine()
    print(f"Envoi des données pixel pour {NUMPIX} pixels (375 bytes)")
    print("Activation avec pixels blancs (255,255,255)")
    
    for i in range(10):
        deleteLine()
        print("Envoi des paquets d'activation\t" + loadingBar(i/5))
        UDPserver.sendto(pixelData, ('<broadcast>', 37020))
        time.sleep(.1)
    
    deleteLine()
    print("Activation terminée \t\t" + loadingBar(1))
    print("Attendez 2 secondes avant de tenter une connexion TCP...")
    UDPserver.close()

def test(args): #fonction qui teste l'ordre des pixels un par un. (à utiliser après avoir configuré les pixels)
    """Test command: send broadcast UDP to light up pixels in range x to y in red.
    Usage: test <start_pixel> <end_pixel>
    Example: test 0 23
    """
    global NUMPIX
    
    if len(args) < 2:
        print("Usage: test <start_pixel> <end_pixel>")
        print("Example: test 0 23")
        return
    
    try:
        start_pixel = int(args[0])
        end_pixel = int(args[1])
    except ValueError:
        print("Erreur: Les arguments doivent être des nombres entiers.")
        return
    
    # Validate range
    if start_pixel < 0 or start_pixel >= NUMPIX:
        print(f"Erreur: start_pixel doit être entre 0 et {NUMPIX-1}")
        return
    
    if end_pixel < 0 or end_pixel >= NUMPIX:
        print(f"Erreur: end_pixel doit être entre 0 et {NUMPIX-1}")
        return
    
    if start_pixel > end_pixel:
        print("Erreur: start_pixel doit être inférieur ou égal à end_pixel")
        return
    
    # Calculate range size
    range_size = end_pixel - start_pixel + 1
    
    # Setup UDP socket for broadcast
    selfIP = getIP()
    UDPserver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    UDPserver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    UDPserver.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    UDPserver.settimeout(1)
    UDPserver.bind((selfIP, 0))
    
    print(f"\nTest séquentiel: pixels {start_pixel} à {end_pixel} en rouge (un par un)")
    print(f"Range: {range_size} pixels")
    
    try:
        # For each pixel in range: current pixel is red, previous pixels are violet
        for pixel_offset in range(range_size):
            current_pixel = start_pixel + pixel_offset
            
            pixel_data = bytearray()
            for i in range(range_size):
                if i == pixel_offset:
                    # Current pixel: red
                    pixel_data.append(int(254))  # Red
                    pixel_data.append(int(0))    # Green
                    pixel_data.append(int(0))    # Blue
                elif i < pixel_offset:
                    # Previous pixels: violet (red + blue)
                    pixel_data.append(int(155))  # Red
                    pixel_data.append(int(0))    # Green
                    pixel_data.append(int(254))  # Blue
                else:
                    # Future pixels: black
                    pixel_data.append(int(0))    # Red
                    pixel_data.append(int(0))    # Green
                    pixel_data.append(int(0))    # Blue
            
            # Send: current pixel red, previous pixels violet
            UDPserver.sendto(pixel_data, ('255.255.255.255', 37020))
            if pixel_offset == 0:
                print(f"  Pixel {current_pixel} allumé en rouge")
            else:
                print(f"  Pixel {current_pixel} allumé en rouge, pixels précédents en violet")
            time.sleep(0.2)  # Wait before next pixel
        
        print(f"\n✓ Test terminé: {range_size} pixels testés")
        
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi: {e}")
    finally:
        UDPserver.close()

def sendConnexionSocket(msg):
    """Send message to connected MetaPixel device"""
    global connexionSocket, connexion, connexionIP
    try:
        connexionSocket.send(bytes(msg, 'utf-8'))
    except:
        print('Connexion perdue !')
        connexion = False
        connexionIP = ''
        connexionSocket.close()

def confDevice(dIP): #fonction qui se connecte à un MetaPixel via TCP
    """Connect to MetaPixel device via TCP"""
    global connexion, connexionIP, connexionSocket
    
    print(f"Tentative de connexion TCP à {dIP[0]}:{PORT}")
    
    connexionSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    connexionSocket.settimeout(MSGWAITTIME)
    
    try:
        print("Connexion en cours...")
        connexionSocket.connect((dIP[0], PORT))
        print("Connexion TCP établie!")
    except TimeoutError:
        print('Connexion impossible, Timeout')
        print("Vérifiez que:")
        print("1. Le MetaPixel est activé avec 'activer'")
        print("2. Vous avez attendu 2 secondes après l'activation")
        print("3. L'IP est correcte")
        return
    except ConnectionRefusedError:
        print('Connexion impossible, connexion refusée')
        print("Le MetaPixel n'accepte pas les connexions TCP")
        print("Vérifiez que le MetaPixel est en mode configuration")
        return
    except Exception as e:
        print(f'Erreur de connexion: {e}')
        return
    
    connexion = True
    connexionIP = dIP[0]
    
    print("Attente du message d'identification...")
    try:
        id_msg = connexionSocket.recv(10)
        print(f"Message reçu: {id_msg}")
        
        if id_msg == b'METAPIXEL':
            print('✔ Identification réussie')
            print("Envoi du message de configuration...")
            connexionSocket.send(confMessage)
            print("Mode configuration activé!")
        else:
            print(f"Mauvais message d'identification: {id_msg}")
            print("Attendu: b'METAPIXEL'")
            connexion = False
            connexionSocket.close()
    except Exception as e:
        print(f"Erreur lors de l'identification: {e}")
        connexion = False
        connexionSocket.close()

def blink(pixel_num): #fonction qui fait clignoter un pixel spécifique pour l'identification
    """Make a specific pixel blink for identification"""
    global connexionSocket, connexion
    
    if not connexion:
        print("Aucune connexion active. Utilisez 'confd <ip>' pour vous connecter.")
        return
    
    try:
        pixel_id = int(pixel_num[0])
        if pixel_id < 0 or pixel_id > 2:  # Each board manages 3 pixels (0, 1, 2)
            print("Numéro de pixel invalide. Doit être 0, 1 ou 2")
            return
        
        print(f"Clignotement du pixel {pixel_id}")
        confMessage = f'b {pixel_id}'
        sendConnexionSocket(confMessage)
        print(f"Pixel {pixel_id} en cours de clignotement...")
        
    except ValueError:
        print("Numéro de pixel invalide. Utilisez: blink <0|1|2>")
    except Exception as e:
        print(f"Erreur lors du clignotement: {e}")

def validate_framerate(framerate_str): #fonction de sécuritéqui valide le format du framerate
    """Validate framerate input format: must be '1/x' where x is an integer between 2 and 240.
    
    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    if not isinstance(framerate_str, str):
        return False, "Format invalide. Vous devez entrer une fraction au format '1/x' (exemple: 1/60)."
    
    # Check if format is "1/x"
    if not framerate_str.startswith('1/'):
        return False, "Format invalide. Vous devez entrer une fraction au format '1/x' (exemple: 1/60). Format reçu: " + framerate_str
    
    # Extract the denominator
    try:
        denominator = int(framerate_str[2:])  # Everything after "1/"
    except ValueError:
        return False, "Format invalide. Le dénominateur doit être un nombre entier. Format attendu: '1/x' où x est un entier entre 2 et 240 (exemple: 1/60)."
    
    # Check range: 2 to 240
    if denominator < 2:
        return False, f"Format invalide. Le dénominateur doit être entre 2 et 240. Valeur reçue: {denominator} (minimum: 2). Format attendu: '1/x' (exemple: 1/60)."
    
    if denominator > 240:
        return False, f"Format invalide. Le dénominateur doit être entre 2 et 240. Valeur reçue: {denominator} (maximum: 240). Format attendu: '1/x' (exemple: 1/60)."
    
    return True, None

def validate_gamma(gamma_str): #fonction de sécurité qui valide le format du gamma
    """Validate gamma input: must be a float between 0.1 and 3.0.
    
    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    try:
        gamma_value = float(gamma_str)
    except (ValueError, TypeError):
        return False, f"Format invalide. Vous devez entrer un nombre décimal entre 0.1 et 3.0. Format reçu: {gamma_str}"
    
    # Check range: 0.1 to 3.0
    if gamma_value < 0.1:
        return False, f"Format invalide. La valeur gamma doit être entre 0.1 et 3.0. Valeur reçue: {gamma_value} (minimum: 0.1)."
    
    if gamma_value > 3.0:
        return False, f"Format invalide. La valeur gamma doit être entre 0.1 et 3.0. Valeur reçue: {gamma_value} (maximum: 3.0)."
    
    return True, None

def validate_luminosity(min_str, max_str): #fonction de sécurité qui valide le format de la luminosité
    """Validate luminosity input: must be two integers between 0 and 254, with min <= max.
    
    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    try:
        lmin = int(min_str)
        lmax = int(max_str)
    except (ValueError, TypeError):
        return False, f"Format invalide. Vous devez entrer deux nombres entiers entre 0 et 254. Format reçu: min={min_str}, max={max_str}"
    
    # Check range: 0 to 254
    if lmin < 0 or lmin > 254:
        return False, f"Format invalide. La valeur min doit être entre 0 et 254. Valeur reçue: {lmin}."
    
    if lmax < 0 or lmax > 254:
        return False, f"Format invalide. La valeur max doit être entre 0 et 254. Valeur reçue: {lmax}."
    
    # Check min <= max
    if lmin > lmax:
        return False, f"Format invalide. La valeur min doit être inférieure ou égale à max. Valeurs reçues: min={lmin}, max={lmax}."
    
    return True, None

def setl (a) : #Vérifier que min != et < à  max!!!
    # Validate luminosity input
    if len(a) < 2:
        print("Usage: setl <min> <max>")
        return
    min_str = str(a[0])
    max_str = str(a[1])
    is_valid, error_msg = validate_luminosity(min_str, max_str)
    if not is_valid:
        print(error_msg)
        return
    
    confMessage = 'l '+str(a[0])+' '+str(a[1])
    confMessage += "\n"
    sendConnexionSocket(confMessage)

def setf(a) : #fonction qui configure le framerate
    # Validate framerate input
    framerate_str = str(a[0]) if a else ""
    is_valid, error_msg = validate_framerate(framerate_str)
    if not is_valid:
        print(error_msg)
        return
    
    confMessage = 'f '
    if type(a[0]) == str :
        confMessage += a[0]
    else :
        confMessage += str(a[0])
    sendConnexionSocket(confMessage)

def setg(a) : #fonction qui configure le gamma
    # Validate gamma input
    if len(a) < 1:
        print("Usage: setg <gamma>")
        return
    gamma_str = str(a[0])
    is_valid, error_msg = validate_gamma(gamma_str)
    if not is_valid:
        print(error_msg)
        return
    
    confMessage = 'g '+str(a[0])
    confMessage += "\n"
    sendConnexionSocket(confMessage)

def batch(args): #fonction qui configure automatiquement un des paramètres (f,l,g) pour tous les MetaPixels scannés.
    #Attention : cette fonction ne fonctionne qu'après avoir scanné les métapixels sur le réseau.
    """Batch apply setf, setl, and/or setg for all scanned IPs.
       Usage:
           batch setf <frametime> setl <min> <max> setg <gamma>
       Any subset/order is allowed.
    """
    # Parse which options are being set, in CLI order
    idx = 0
    ops = []
    while idx < len(args):
        if args[idx] == 'setf' and idx+1 < len(args):
            ops.append(('setf', [args[idx+1]]))
            idx += 2
        elif args[idx] == 'setl' and idx+2 < len(args):
            ops.append(('setl', [args[idx+1], args[idx+2]]))
            idx += 3
        elif args[idx] == 'setg' and idx+1 < len(args):
            ops.append(('setg', [args[idx+1]]))
            idx += 2
        else:
            print(f'Argument batch inconnu ou incomplet: {args[idx:]}')
            return

    if not ops:
        print('Aucune opération à exécuter. Spécifiez au moins un des setf, setl ou setg!')
        return

    # Validate all operations BEFORE connecting to any board
    for opname, params in ops:
        if opname == 'setf':
            framerate_str = str(params[0]) if params else ""
            is_valid, error_msg = validate_framerate(framerate_str)
            if not is_valid:
                print(f"❌ Erreur de validation pour setf: {error_msg}")
                print("La commande batch n'a pas été exécutée.")
                return
        elif opname == 'setl':
            min_str = str(params[0]) if len(params) > 0 else ""
            max_str = str(params[1]) if len(params) > 1 else ""
            is_valid, error_msg = validate_luminosity(min_str, max_str)
            if not is_valid:
                print(f"❌ Erreur de validation pour setl: {error_msg}")
                print("La commande batch n'a pas été exécutée.")
                return
        elif opname == 'setg':
            gamma_str = str(params[0]) if params else ""
            is_valid, error_msg = validate_gamma(gamma_str)
            if not is_valid:
                print(f"❌ Erreur de validation pour setg: {error_msg}")
                print("La commande batch n'a pas été exécutée.")
                return

    try:
        with open('scanned_ips.txt', 'r') as f:
            ips = [line.strip() for line in f.readlines() if line.strip()]
    except FileNotFoundError:
        print("Aucun fichier 'scanned_ips.txt' trouvé.")
        print("Exécutez d'abord la commande 'scan' pour détecter les MetaPixels.")
        return

    if not ips:
        print("Aucune IP trouvée dans le fichier 'scanned_ips.txt'")
        return

    print(f"\nBatch configuration pour {len(ips)} MetaPixel(s)...\n")
    successful = []
    failed = []

    call_idx = 0
    for i, ip in enumerate(ips, 1):
        try:
            print(f"  Connexion à {ip}...")
            confDevice([ip])
            if not connexion:
                print(f"  ❌ Échec de connexion à {ip}")
                failed.append(ip)
                continue
            print(f"  ✔ Connecte a {ip}")
            for opname, params in ops:
                call_idx += 1
                if opname == 'setf':
                    setf([params[0]])
                    time.sleep(0.5) #attente de 0.5 secondes avant de passer à la prochaine opération.
                elif opname == 'setl':
                    setl([params[0], params[1]])
                    time.sleep(0.5)
                elif opname == 'setg':
                    setg([params[0]])
                    time.sleep(0.5)
            time.sleep(1) #attente de 1 seconde avant de sauvegarder et fermer la connexion.
            print("  Sauvegarde et fermeture ...")
            saveExit([])
            print(f"  ✔ Configuration terminée pour {ip}")
            successful.append(ip)
        except Exception as e:
            print(f"  ❌ Erreur: {e}")
            failed.append(ip)

    print(f"\n{'='*50}")
    print(f"Résumé de la configuration:")
    print(f"  ✅ Réussis: {len(successful)}")
    print(f"  ❌ Échecs: {len(failed)}")
    if successful:
        print(f"\nMetaPixels configurés avec succès:")
        for ip in successful:
            print(f"  - {ip}")
    if failed:
        print(f"\nMetaPixels en échec:")
        for ip in failed:
            print(f"  - {ip}")
    
    # Summary
    print(f"\n{'='*50}")
    print(f"Résumé de la configuration:")
    print(f"  ✅ Réussis: {len(successful)}")
    print(f"  ❌ Échecs: {len(failed)}")
    
    if successful:
        print(f"\nMetaPixels configurés avec succès:")
        for ip in successful:
            print(f"  - {ip}")
    
    if failed:
        print(f"\nMetaPixels en échec:")
        for ip in failed:
            print(f"  - {ip}")

def mapall(args): #fonction allume tous les pixels un par un pour tous les MetaPixels scannés. évite de se connecter à chaque metapixel pour le mapper.
    #Attention : cette fonction ne fonctionne qu'après avoir scanné les métapixels sur le réseau.
    """Automatically map all pixels for all scanned boards.
    For each board, blinks each pixel (0, 1, 2) and asks user for coordinate input.
    User can enter an integer (0-125) or 'p' to skip (sets coordinate to 0).
    """
    # Read scanned IPs
    try:
        with open('scanned_ips.txt', 'r') as f:
            ips = [line.strip() for line in f.readlines() if line.strip()]
    except FileNotFoundError:
        print("Aucun fichier 'scanned_ips.txt' trouvé.")
        print("Exécutez d'abord la commande 'scan' pour détecter les MetaPixels.")
        return

    if not ips:
        print("Aucune IP trouvée dans le fichier 'scanned_ips.txt'")
        return

    print(f"\n{'='*60}")
    print(f"Mapping automatique pour {len(ips)} board(s)")
    print(f"{'='*60}\n")

    # Store mapping results for summary
    mapping_results = {}  # {ip: {pixel_id: coordinate}}
    successful_boards = []
    failed_boards = []

    # Process each board
    for board_idx, ip in enumerate(ips, 1):
        print(f"\n{'─'*60}")
        print(f"Board {board_idx}/{len(ips)}: {ip}")
        print(f"{'─'*60}")
        
        # Connect to board
        try:
            print(f"Connexion à {ip}...")
            confDevice([ip])
            time.sleep(0.5)
            
            if not connexion:
                print(f"❌ Échec de connexion à {ip}")
                failed_boards.append(ip)
                mapping_results[ip] = None
                continue
            
            print(f"✔ Connecté à {ip}\n")
            mapping_results[ip] = {}
            
            # Process each pixel (0, 1, 2)
            for pixel_id in range(3):
                print(f"  Pixel {pixel_id}/2 - Board {board_idx}/{len(ips)} ({ip})")
                
                # Blink the pixel
                print(f"    Clignotement du pixel {pixel_id}...")
                blink([str(pixel_id)])
                time.sleep(0.5)
                
                # Ask for user input
                while True:
                    try:
                        user_input = input(f"    Entrez l'index du pixel (0-125), 'p' pour passer, ou 'b' pour refaire clignoter: ").strip()
                        
                        # Check if user wants to blink again
                        if user_input.lower() == 'b':
                            print(f"    Clignotement du pixel {pixel_id}...")
                            blink([str(pixel_id)])
                            time.sleep(0.5) 
                            continue  # Redemander l'input
                        
                        # Check if user wants to skip
                        if user_input.lower() == 'p':
                            coordinate = 0
                            break
                        
                        # Try to parse as integer
                        coordinate = int(user_input)
                        
                        # Validate range
                        if coordinate < 0 or coordinate > NUMPIX:
                            print(f"    ❌ Format invalide. L'index doit être entre 0 et {NUMPIX} (ou 'p' pour passer, 'b' pour refaire clignoter).")
                            continue
                        
                        break
                        
                    except ValueError:
                        print(f"    ❌ Format invalide. Entrez un nombre entier (0-125), 'p' pour passer, ou 'b' pour refaire clignoter.")
                        continue
                    except KeyboardInterrupt:
                        print("\n    Mapping interrompu par l'utilisateur.")
                        saveExit([])
                        return
                
                # Send configuration command
                confMessage = f'c {pixel_id} {coordinate}'
                sendConnexionSocket(confMessage)
                time.sleep(0.5) #attente de 0.5 secondes avant de passer à la prochaine opération.
                
                mapping_results[ip][pixel_id] = coordinate
                
                if coordinate == 0:
                    print(f"    ✓ Pixel {pixel_id} passé (coordonnée: 0)")
                else:
                    print(f"    ✓ Pixel {pixel_id} configuré avec l'index {coordinate}")
                
                print()  # Empty line for readability
            
            # Save and exit
            print(f"  Sauvegarde de la configuration pour {ip}...")
            saveExit([])
            time.sleep(1) #attente de 1 seconde avant de passer au métapixel suivant.
            print(f"  ✔ Configuration sauvegardée pour {ip}")
            successful_boards.append(ip)
            
        except Exception as e:
            print(f"  ❌ Erreur lors du mapping de {ip}: {e}")
            failed_boards.append(ip)
            mapping_results[ip] = None
            # Try to close connection if still open
            if connexion:
                try:
                    saveExit([])
                except:
                    pass
            continue

    # Display summary
    print(f"\n{'='*60}")
    print("Résumé du mapping")
    print(f"{'='*60}")
    print(f"  ✅ Boards configurés avec succès: {len(successful_boards)}")
    print(f"  ❌ Boards en échec: {len(failed_boards)}")
    
    if successful_boards:
        print(f"\n  Boards configurés:")
        for ip in successful_boards:
            print(f"    - {ip}")
            if ip in mapping_results and mapping_results[ip]:
                for pixel_id in sorted(mapping_results[ip].keys()):
                    coord = mapping_results[ip][pixel_id]
                    if coord == 0:
                        print(f"      Pixel {pixel_id}: passé (0)")
                    else:
                        print(f"      Pixel {pixel_id}: {coord}")
    
    if failed_boards:
        print(f"\n  Boards en échec:")
        for ip in failed_boards:
            print(f"    - {ip}")
    
    print(f"{'='*60}\n")

def setc(pixel_num): #fonction qui configure la coordonnée pour un pixel spécifique dans un MetaPixel scanné.
    """Configure pixel - step 1: select pixel to configure"""
    global pixel_config
    
    if not connexion:
        print("Aucune connexion active. Utilisez 'confd <ip>' pour vous connecter.")
        return
    
    try:
        pixel_id = int(pixel_num[0])
        if pixel_id < 0 or pixel_id > 2:  # Each board manages 3 pixels (0, 1, 2)
            print("Numéro de pixel invalide. Doit être 0, 1 ou 2")
            return
        print("Entrez l'index du pixel dans la matrice (0-125):")
        while True:
            try:
                new_coordinate = int(input(">>> "))
                if new_coordinate < 0 or new_coordinate > NUMPIX:
                    print("Index invalide. Doit être entre 0 et {NUMPIX}")
                    continue
                    
                pixel_config[pixel_id] = new_coordinate
                
                # Send configuration to device
                confMessage = f'c {pixel_id} {new_coordinate}'
                sendConnexionSocket(confMessage)
                
                print(f"Pixel physique {pixel_id} configuré avec l'index {new_coordinate}")
                print_config()
                break    
            except ValueError:
                print("Veuillez entrer un nombre entier valide:")
            except KeyboardInterrupt:
                print("\nConfiguration annulée")
                break
                
    except ValueError:
        print("Numéro de pixel invalide. Utilisez: setc <numéro_pixel>")

def print_config():
    """Print current configuration"""
    print("\n--- Configuration actuelle ---")
    if pixel_config:
        for pixel_id, pixel_num in sorted(pixel_config.items()):
            print(f"Pixel {pixel_id}: {pixel_num}")
    else:
        print("Aucune configuration")
    print("-----------------------------\n")

def lsd(args): #fonction qui affiche la configuration du MetaPixel connecté.
    """List configuration of connected MetaPixel device"""
    global connexionSocket, connexion
    
    if not connexion:
        print("Aucune connexion active. Utilisez 'confd <ip>' pour vous connecter.")
        return
    
    try:
        print("Demande de la configuration...")
        confMessage = 'i 0'
        sendConnexionSocket(confMessage)
        
        # Receive configuration data
        config_data = connexionSocket.recv(500)
        config_str = str(config_data, 'utf-8')
        
        print("Configuration du MetaPixel:")
        print("=" * 40)
        
        # Parse and display configuration
        lines = config_str.strip().split('\n')
        pixel_coords = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('Coordonnées du pixel'):
                # Extract pixel info: "Coordonnées du pixel 0 : face 0 (1,0)"
                parts = line.split(':')
                if len(parts) == 2:
                    pixel_part = parts[0].strip()
                    coord_part = parts[1].strip()
                    
                    # Extract pixel number
                    pixel_num = pixel_part.split()[-1]     
                try:
                    pixel_coords[pixel_num] = int(coord_part)
                except ValueError:
                    pixel_coords[pixel_num] = coord_part
            elif line.startswith('Framtime'):
                # Extract framerate info: "Framtime : 0.016666666666666666 (60.0FPS)"
                if '(' in line and 'FPS' in line:
                    fps_part = line.split('(')[1].split(')')[0]
                    print(f"  Framerate: {fps_part}")
                else:
                    print(f"  {line}")
            elif line.startswith('Gamma'):
                print(f"  {line}")
            # Luminosity passthrough (match any line that mentions luminosity)
            elif 'lumin' in line.lower():
                print(f"  {line}")
            elif line and not line.startswith('='):
                print(f"  {line}")
        
        # Display pixel coordinates as integers
        if pixel_coords:
            print("  Pixel Coordinates:")
            for pixel_num in sorted(pixel_coords.keys()):
                print(f"    Pixel {pixel_num}: {pixel_coords[pixel_num]}")
        
        print("=" * 40)
        
    except Exception as e:
        print(f"Erreur lors de la récupération de la configuration: {e}")

def saveExit(a): #fonction qui sauvegarde la configuration et ferme la connexion.
    #Attention : Il faut bien penser à sauvegarder et quitter après chaque opération pour éviter de faire crash le métapixel.
    """Save configuration and exit"""
    global connexionIP, connexion, connexionSocket
    
    if not connexion:
        print("Aucune connexion active.")
        return
    
    confMessage = 'e 0'
    sendConnexionSocket(confMessage)
    
    print("Configuration sauvegardée et connexion fermée")
    connexionIP = ''
    connexion = False
    connexionSocket.close()

def help_command(a): #fonction qui affiche les commandes disponibles.
    """Display help information"""
    print("""
Commandes disponibles:
  activer                   - Active les MetaPixels sur le réseau
  scan [subnet] [min] [max] - Scanne les MetaPixels (ex: scan 192.168.10 1 60)
  confd <ip>                - Se connecte à un MetaPixel
  lsd                       - Affiche la configuration du MetaPixel connecté
  blink <0|1|2>             - Fait clignoter un pixel pour l'identifier
  setc <pixel>              - Configure un pixel (étape 1: sélectionner le pixel)
  setf <frametime>          - Configure le framerate (ex: 0.2 ou 1/24)
  setl <max>|<min> <max>    - Configure la luminosité (0-254), ex: setl 220 ou setl 5 220
  setg <gamma>              - Configure le gamma (0.1-3.0), ex: setg 2.2
  batch <set<(f,l,g)>>      - Configure automatiquement un des parametres (f,l,g) pour tous les MetaPixels scannés
  mapall                    - Mapping automatique de tous les pixels pour tous les MetaPixels scannés
  test <start> <end>        - Test: allume en rouge les pixels de start à end en broadcast (ex: test 0 23)
  sexit                     - Sauvegarde et ferme la connexion
  help                      - Affiche cette aide
  quit                      - Quitte le programme
""")

def quit_program(a): #fonction qui quitte le programme.
    """Quit the program"""
    global running
    running = False
    print("Au revoir!")

def parse_command(user_input):
    """Parse user input into command and arguments"""
    parts = user_input.strip().split()
    if not parts:
        return None, []
    
    command = parts[0].lower()
    args = parts[1:] if len(parts) > 1 else []
    return command, args

def main():
    """Main program loop"""
    print("=== TCPconf Simplifié ===")
    print("Tapez 'help' pour voir les commandes disponibles")
    
    while running:
        try:
            if connexion:
                user_input = input(f"{connexionIP} {prefix}")
            else:
                user_input = input(prefix)
            
            command, args = parse_command(user_input)
            
            if command == 'activer':
                activer(args)
            elif command == 'scan':
                scan(args)
            elif command == 'confd':
                if args:
                    confDevice(args)
                else:
                    print("Usage: confd <ip>")
            elif command == 'lsd':
                lsd(args)
            elif command == 'blink':
                if args:
                    blink(args)
                else:
                    print("Usage: blink <0|1|2>")
            elif command == 'setc':
                if args:
                    setc(args)
                else:
                    print("Usage: setc <pixel>")
            elif command == 'setf':
                if args:
                    setf(args)
                else:
                    print("Usage: setf <frametime>")
            elif command == 'setl':
                if args:
                    # Allow 1 or 2 args; pass through as-is
                    setl(args[:2])
                else:
                    print("Usage: setl <max>  ou  setl <min> <max>")
            elif command == 'setg':
                if args:
                    setg(args[:1])
                else:
                    print("Usage: setg <gamma>")
            elif command == 'batch':
                if args:
                    batch(args)
                else:
                    print("Usage: batch setf <frametime> [setl <min> <max>] [setg <gamma>]")
            elif command == 'mapall':
                mapall(args)
            elif command == 'test':
                if args:
                    test(args)
                else:
                    print("Usage: test <start_pixel> <end_pixel>")
                    print("Example: test 0 23")
            elif command == 'sexit':
                saveExit(args)
            elif command == 'help':
                help_command(args)
            elif command == 'quit':
                quit_program(args)
            elif command is None:
                continue
            else:
                print(f"Commande '{command}' non reconnue. Tapez 'help' pour voir les commandes disponibles.")
                
        except KeyboardInterrupt:
            print("\nUtilisez 'quit' pour quitter le programme")
        except Exception as e:
            print(f"Erreur: {e}")

if __name__ == "__main__":
    main()
