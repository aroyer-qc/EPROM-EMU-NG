<a id="top"></a>

<p align="center">
  <img src="eprom.png" width="96" alt="EPROM EMU NG logo">
</p>

<p align="center">
  <b>English</b> | <a href="#francais">Français</a>
</p>

<h1 align="center">EPROM EMU NG - Graphical Interface</h1>[![Donate](https://img.shields.io/badge/Donate-PayPal-green.svg)](https://www.paypal.me/aroyerqc)

<p align="center">
  A graphical interface to program the <b>EPROM EMU NG</b> emulator over a serial port,
  with a built-in terminal to follow the exchanges with the emulator.
</p>

This project builds on the work of **Kris Sekula** (EPROM-EMU-NG, [mygeekyhobby.com](http://mygeekyhobby.com)).
The original script laid the foundations: the emulator protocol, image loading and the command-line mode.
This version adds a graphical interface that stays open during the transfer, a built-in terminal and a standalone Windows executable.

---

## Preview

| Original version | Current version |
|:---:|:---:|
| ![Original interface](Images/originalGUI.png) | ![Current interface](Images/Gui.png) |

---

## Feature details

### Built-in terminal

![Terminal](Images/Terminal.png)

Click **Terminal** to open the exchange log. Each frame is timestamped and shows its direction (`TX` sent to the emulator, `RX` received), its length and its content. Commands, data and errors use different colours, so a failed exchange is easy to spot. **Emulation ON** / **Emulation OFF** send the matching command, **Clear** empties the view and **Save log...** writes it to a file.

### HEX view

![HexView](Images/HexView.png)

Click **HexView** to see the loaded image as a hex dump with an ASCII column, sized to the selected EPROM.

* **Editing**: click a byte and type. The hex column accepts `0-9` and `A-F` only; the ASCII column accepts printable characters. Typing overwrites, it never inserts or deletes. Arrow keys, Tab and Up/Down move the cursor.
* **Changes**: modified bytes turn orange, so they are easy to find against the original file. They are sent when you click **Program**. The image file on disk is not modified.
* **Search**: type text in the ASCII field or hex bytes in the Hex field (the two fields stay synchronized), then click **Search** or press Enter. Each click moves to the next occurrence and wraps around at the end. The status line shows the number of occurrences found and the current position. Changing the image clears the search result.

### Data map

<img src="Images/DataMap.png" width="320" alt="Data map">

Click **Data map** to open a pop-up showing the loaded image in 64-byte blocks: `*` means the block contains data, `-` means it is empty. The addresses are listed on the left. Close the window when you are done. The 64-byte size only affects this display; the transfer to the emulator still uses its own 128-byte blocks.

---

## What changed

| Area | Original version | Current version |
|---|---|---|
| **Window during transfer** | The window closes after *Submit* and the transfer continues in the console. | The window stays open with a progress bar and status message from start to finish. |
| **Exchange display** | Text output scrolling in the console. | **Built-in terminal** (*Terminal* button at the top right): timestamped TX/RX frames, colour-coded (commands, data, errors). |
| **Emulator commands** | Not available from the interface. | *Emulation ON* / *Emulation OFF* buttons in the terminal. |
| **Log** | Not available. | *Clear* and *Save log...* buttons in the terminal. |
| **HEX view** | Not available. | *HexView* button at the top right: hex and ASCII dump of the loaded image, mapped to the selected EPROM size. Bytes can be edited in place (overwrite only); modified bytes are shown in orange and are programmed. A bottom bar with synchronized ASCII and Hex fields and a *Search* button finds each occurrence in turn, with a status line showing the count. |
| **Image preview** | Not available. | Format, size, address span, checksum and capacity shown before programming. Loading errors are reported in the window. |
| **Memory map** | Written to the console after loading. | *Data map* button: a pop-up map in 64-byte blocks of the loaded image. |
| **Connection** | Port chosen before each submit. | Explicit *Connect* / *Disconnect* buttons and *Refresh* for the port list. |
| **Branding** | Standard window icon. | **EPROM** icon in the title bar and taskbar, **MGH** and **Digini** logos in the footer. |
| **Installation** | Python and libraries installed by hand. | `build.ps1` script that creates a virtual environment, installs the dependencies and produces a **standalone Windows executable**. |

> [!NOTE]
> This version is **GUI-only**. The command-line options (`-mem`, `-spi`, `-auto`, `-start`, `-map`) are not included here.
> For command-line use, the original script `EPROM_EMU_NG_2.0rc10.py` remains the reference.

---

## Installation

### Requirements
* Windows 10 or 11
* Python 3.12 (tested)
* USB-serial driver for the emulator if needed (CH340 chip on most clones). See the SparkFun guide referenced in the original README.

### Run from source

```powershell
python -m pip install -r requirements.txt
python EPROM_EMU_NG_2.0rc10_GUI.py
```

### Build the executable

```powershell
.\build.ps1                  # creates .venv, installs dependencies, generates the icon, builds the executable
.\build.ps1 -SkipInstall     # rebuilds without reinstalling dependencies
```

If PowerShell blocks script execution:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

The executable is created at `dist\EPROM_EMU_NG_GUI.exe`. Logos and icon are embedded, so it can be copied and run on its own.

---

## Usage

1. **Image**: click *Browse* and choose the file (`.bin`, `.rom`, `.img`, `.hex`, `.ihx`). For binary files, set the start address.
2. **Serial port**: select the emulator's COM port (*Refresh* if needed).
3. **EPROM**: choose the emulated type, from 2716 to 27512.
4. **Options**:
   * *Save to SPI EEPROM*: saves the image to the emulator's SPI memory.
   * *Auto load from SPI on startup*: reloads the image when the emulator starts.
5. Click **Connect**, then **Program**. Progress and result appear in the window.
6. Click **Terminal** to follow the exchanges, send *Emulation ON/OFF* or save the log.
7. Click **HexView** to inspect the loaded data. Edit bytes in the hex column (`0-9`, `A-F`) or the ASCII column (printable characters) by overwriting; modified bytes turn orange and are sent when you program. Use the bottom bar to type ASCII or hex (the two fields stay synchronized) and click **Search** (or press Enter) to jump to each occurrence in turn; the status line shows the count. Nothing is read back from the emulator.
8. Click **Data map** to see which 64-byte blocks of the loaded image contain data (`*`) and which are empty (`-`). The window can be closed after viewing.

### Supported EPROM types

| Type | Capacity |
|---|---|
| 2716 | 2 KB |
| 2732 | 4 KB |
| 2764 / 2864 | 8 KB |
| 27128 | 16 KB |
| 27256 / 28256 | 32 KB |
| 27512 | 64 KB |

### Firmware
The recommended firmware and compatible versions are listed in the [original README](Software/README.MD) (`Software` folder).

---

## Project files

| File | Role |
|---|---|
| `EPROM_EMU_NG_2.0rc10_GUI.py` | Graphical interface (Tkinter) |
| `requirements.txt` | Python dependencies (`pyserial`, `pyinstaller`, `pillow`) |
| `build.ps1` | Dependency installation and executable build |
| `eprom.png` | Application icon (title bar, taskbar) |
| `MGH.png`, `digini.png` | Footer logos |
| `Images/` | Screenshots |

---

## Credits and license

* **Original NG software**: Copyright (c) 2020 Kris Sekula, Apache License 2.0. See [mygeekyhobby.com](http://mygeekyhobby.com).
* **Graphical interface**: Copyright (c) 2026 Alain Royer, Digini. Provided as is, without warranty (Apache License 2.0).

<p align="center">
  <img src="MGH.png" height="40" alt="My Geeky Hobby">&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="digini.png" height="40" alt="Digini">
</p>

<p align="center">
  <a href="#francais">Lire en français ↓</a>
</p>

---

<a id="francais"></a>

<p align="center">
  <a href="#top">English</a> | <b>Français</b>
</p>

<p align="center">
  <img src="eprom.png" width="96" alt="Logo EPROM EMU NG">
</p>

<h1 align="center">EPROM EMU NG - Interface graphique</h1>

<p align="center">
  Interface graphique pour programmer l'émulateur d'EPROM <b>EPROM EMU NG</b> via le port série,
  avec un terminal intégré pour suivre les échanges avec l'émulateur.
</p>

Ce projet repose sur le travail de **Kris Sekula** (EPROM-EMU-NG, [mygeekyhobby.com](http://mygeekyhobby.com)).
Le script original a posé les bases : le protocole avec l'émulateur, le chargement des images et le mode ligne de commande.
Cette version ajoute une interface graphique qui reste ouverte pendant le transfert, un terminal intégré et un exécutable Windows autonome.

---

## Aperçu

| Version originale | Version actuelle |
|:---:|:---:|
| ![Interface originale](Images/originalGUI.png) | ![Interface actuelle](Images/Gui.png) |

---

## Détail des fonctionnalités

### Terminal intégré

![Terminal](Images/Terminal.png)

Cliquer sur **Terminal** pour ouvrir le journal des échanges. Chaque trame est horodatée et indique son sens (`TX` envoyé à l'émulateur, `RX` reçu), sa longueur et son contenu. Les commandes, les données et les erreurs ont des couleurs différentes, ce qui permet de repérer rapidement un échec. **Emulation ON** / **Emulation OFF** envoient la commande correspondante, **Effacer** vide l'affichage et **Enregistrer le log...** l'écrit dans un fichier.

### Vue HEX

![HexView](Images/HexView.png)

Cliquer sur **HexView** pour voir l'image chargée sous forme de dump hexadécimal avec une colonne ASCII, dimensionné à l'EPROM sélectionnée.

* **Édition** : cliquer sur un octet et saisir. La colonne hex accepte seulement `0-9` et `A-F` ; la colonne ASCII accepte les caractères imprimables. La saisie remplace l'octet, elle n'insère ni ne supprime jamais. Les flèches, Tab et Haut/Bas déplacent le curseur.
* **Modifications** : les octets modifiés passent en orange pour les repérer facilement par rapport au fichier original. Ils sont envoyés lorsqu'on clique sur **Program**. Le fichier image sur le disque n'est pas modifié.
* **Recherche** : saisir du texte dans le champ ASCII ou des octets hex dans le champ Hex (les deux champs restent synchronisés), puis cliquer sur **Search** ou appuyer sur Entrée. Chaque clic passe à l'occurrence suivante et revient au début à la fin. La ligne d'état indique le nombre d'occurrences trouvées et la position courante. Un rechargement d'image efface le résultat de la recherche.

### Carte mémoire (Data map)

<img src="Images/DataMap.png" width="320" alt="Carte mémoire">

Cliquer sur **Data map** pour ouvrir une fenêtre contextuelle qui montre l'image chargée par blocs de 64 octets : `*` signifie que le bloc contient des données, `-` qu'il est vide. Les adresses sont listées à gauche. Fermer la fenêtre après consultation. La taille de 64 octets ne concerne que cet affichage ; le transfert vers l'émulateur utilise toujours ses propres blocs de 128 octets.

---

## Ce qui a changé

| Domaine | Version originale | Version actuelle |
|---|---|---|
| **Fenêtre pendant le transfert** | La fenêtre se ferme après *Submit* et le transfert continue dans la console. | La fenêtre reste ouverte avec barre de progression et message de statut, du début à la fin du transfert. |
| **Affichage des échanges** | Sortie texte défilant dans la console. | **Terminal intégré** (bouton *Terminal* en haut à droite) : trames TX/RX horodatées, code couleur (commandes, données, erreurs). |
| **Commandes de l'émulateur** | Non disponibles depuis l'interface. | Boutons *Emulation ON* / *Emulation OFF* dans le terminal. |
| **Journal** | Non disponible. | Boutons *Effacer* et *Enregistrer le log...* dans le terminal. |
| **Vue hexadécimale** | Non disponible. | Bouton *HexView* en haut à droite : affichage hexadécimal et ASCII de l'image chargée, ramenée à la taille de l'EPROM sélectionnée. Les octets se modifient sur place (remplacement seulement) ; les octets modifiés apparaissent en orange et sont programmés. Une barre en bas avec les champs ASCII et Hex synchronisés et un bouton *Search* trouve chaque occurrence tour à tour, avec le nombre d'occurrences affiché. |
| **Aperçu de l'image** | Non disponible. | Format, taille, plage d'adresses, checksum et capacité affichés avant la programmation. Les erreurs de chargement sont signalées dans la fenêtre. |
| **Carte mémoire** | Écrite dans la console après le chargement. | Bouton *Data map* : fenêtre contextuelle avec la carte par blocs de 64 octets de l'image chargée. |
| **Connexion** | Choix du port à chaque envoi. | Boutons *Connect* / *Disconnect* explicites et *Refresh* pour la liste des ports. |
| **Identité visuelle** | Présentation sobre centrée sur les champs. | Icône **EPROM** dans la barre de titre et la barre des tâches, logos **MGH** et **Digini** dans le pied de page. |
| **Installation** | Python + bibliothèques à installer à la main. | Script `build.ps1` qui crée un environnement virtuel, installe les dépendances et produit un **exécutable Windows autonome**. |

> [!NOTE]
> Cette version est **uniquement graphique**. Les options en ligne de commande (`-mem`, `-spi`, `-auto`, `-start`, `-map`) ne sont pas reprises ici.
> Pour un usage en ligne de commande, le script original `EPROM_EMU_NG_2.0rc10.py` reste la référence.

---

## Installation

### Prérequis
* Windows 10 ou 11
* Python 3.12 (testé)
* Pilote USB-série de l'émulateur, si nécessaire (puce CH340 sur la plupart des clones). Voir le guide SparkFun référencé dans le README original.

### Lancer depuis les sources

```powershell
python -m pip install -r requirements.txt
python EPROM_EMU_NG_2.0rc10_GUI.py
```

### Construire l'exécutable

```powershell
.\build.ps1                  # crée .venv, installe les dépendances, génère l'icône, construit l'exécutable
.\build.ps1 -SkipInstall     # reconstruit sans réinstaller les dépendances
```

Si PowerShell bloque l'exécution du script :

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

L'exécutable est créé dans `dist\EPROM_EMU_NG_GUI.exe`. Les logos et l'icône sont inclus dans l'exécutable : il peut être copié et lancé seul.

---

## Utilisation

1. **Image** : cliquer sur *Browse* et choisir le fichier (`.bin`, `.rom`, `.img`, `.hex`, `.ihx`). Pour un binaire, indiquer l'adresse de départ.
2. **Port série** : sélectionner le port COM de l'émulateur (*Refresh* si besoin).
3. **EPROM** : choisir le type émulé, de 2716 à 27512.
4. **Options** :
   * *Save to SPI EEPROM* : sauvegarde l'image dans la mémoire SPI de l'émulateur.
   * *Auto load from SPI on startup* : recharge l'image au démarrage de l'émulateur.
5. Cliquer sur **Connect**, puis sur **Program**. La progression et le résultat s'affichent dans la fenêtre.
6. Cliquer sur **Terminal** pour suivre les échanges, envoyer *Emulation ON/OFF* ou enregistrer le log.
7. Cliquer sur **HexView** pour consulter les données chargées. Modifier les octets dans la colonne hex (`0-9`, `A-F`) ou ASCII (caractères imprimables) par remplacement ; les octets modifiés passent en orange et sont envoyés lors de la programmation. Utiliser la barre en bas pour saisir de l'ASCII ou de l'hex (les deux champs restent synchronisés) et cliquer sur **Search** (ou Entrée) pour aller à chaque occurrence tour à tour ; la ligne d'état affiche le nombre. Rien n'est relu depuis l'émulateur.
8. Cliquer sur **Data map** pour voir quels blocs de 64 octets de l'image contiennent des données (`*`) et lesquels sont vides (`-`). La fenêtre se ferme après consultation.

### Types d'EPROM pris en charge

| Type | Capacité |
|---|---|
| 2716 | 2 KB |
| 2732 | 4 KB |
| 2764 / 2864 | 8 KB |
| 27128 | 16 KB |
| 27256 / 28256 | 32 KB |
| 27512 | 64 KB |

### Firmware
Le firmware recommandé et les versions compatibles sont indiqués dans le [README original](Software/README.MD) (dossier `Software`).

---

## Fichiers du projet

| Fichier | Rôle |
|---|---|
| `EPROM_EMU_NG_2.0rc10_GUI.py` | Interface graphique (Tkinter) |
| `requirements.txt` | Dépendances Python (`pyserial`, `pyinstaller`, `pillow`) |
| `build.ps1` | Installation des dépendances et construction de l'exécutable |
| `eprom.png` | Icône de l'application (barre de titre, barre des tâches) |
| `MGH.png`, `digini.png` | Logos du pied de page |
| `Images/` | Captures d'écran |

---

## Crédits et licence

* **Logiciel NG original** : Copyright (c) 2020 Kris Sekula, Apache License 2.0. Voir [mygeekyhobby.com](http://mygeekyhobby.com).
* **Interface graphique** : Copyright (c) 2026 Alain Royer, Digini. Logiciel fourni tel quel, sans garantie (Apache License 2.0).

<p align="center">
  <img src="MGH.png" height="40" alt="My Geeky Hobby">&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="digini.png" height="40" alt="Digini">
</p>

<p align="center">
  <a href="#top">↑ Read in English</a>
</p>
