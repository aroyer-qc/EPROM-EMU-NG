<a id="top"></a>

<p align="center">
  <img src="eprom.png" width="96" alt="EPROM EMU NG logo">
</p>

<p align="center">
  <b>English</b> | <a href="#francais">Français</a>
</p>

<h1 align="center">EPROM EMU NG - Graphical Interface</h1>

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

## What changed

| Area | Original version | Current version |
|---|---|---|
| **Window during transfer** | The window closes after *Submit* and the transfer continues in the console. | The window stays open with a progress bar and status message from start to finish. |
| **Exchange display** | Text output scrolling in the console. | **Built-in terminal** (*Terminal* button at the top right): timestamped TX/RX frames, colour-coded (commands, data, errors). |
| **Emulator commands** | Not available from the interface. | *Emulation ON* / *Emulation OFF* buttons in the terminal. |
| **Log** | Not available. | *Clear* and *Save log...* buttons in the terminal. |
| **Image preview** | Not available. | Format, size, address span, checksum and capacity shown before programming. Loading errors are reported in the window. |
| **Memory map** | Shown once the image is loaded. | *Show data map* option: a map in 128-byte blocks written to the terminal. |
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
python EPROM_EMU_NG_2.0rc10_GUI1.py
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
   * *Show data map*: prints the memory usage map to the terminal.
5. Click **Connect**, then **Program**. Progress and result appear in the window.
6. Click **Terminal** to follow the exchanges, send *Emulation ON/OFF* or save the log.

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
| `EPROM_EMU_NG_2.0rc10_GUI1.py` | Graphical interface (Tkinter) |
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

## Ce qui a changé

| Domaine | Version originale | Version actuelle |
|---|---|---|
| **Fenêtre pendant le transfert** | La fenêtre se ferme après *Submit* et le transfert continue dans la console. | La fenêtre reste ouverte avec barre de progression et message de statut, du début à la fin du transfert. |
| **Affichage des échanges** | Sortie texte défilant dans la console. | **Terminal intégré** (bouton *Terminal* en haut à droite) : trames TX/RX horodatées, code couleur (commandes, données, erreurs). |
| **Commandes de l'émulateur** | Non disponibles depuis l'interface. | Boutons *Emulation ON* / *Emulation OFF* dans le terminal. |
| **Journal** | Non disponible. | Boutons *Effacer* et *Enregistrer le log...* dans le terminal. |
| **Aperçu de l'image** | Non disponible. | Format, taille, plage d'adresses, checksum et capacité affichés avant la programmation. Les erreurs de chargement sont signalées dans la fenêtre. |
| **Carte mémoire** | Affichée à la fin du chargement de l'image. | Option *Show data map* : carte par blocs de 128 octets, écrite dans le terminal. |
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
python EPROM_EMU_NG_2.0rc10_GUI1.py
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
   * *Show data map* : affiche la carte d'utilisation mémoire dans le terminal.
5. Cliquer sur **Connect**, puis sur **Program**. La progression et le résultat s'affichent dans la fenêtre.
6. Cliquer sur **Terminal** pour suivre les échanges, envoyer *Emulation ON/OFF* ou enregistrer le log.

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
| `EPROM_EMU_NG_2.0rc10_GUI1.py` | Interface graphique (Tkinter) |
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
