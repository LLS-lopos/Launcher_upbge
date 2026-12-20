# sera une fenêtre de bibliothèque de jeu créer avec le Lanceur

import os
import platform
from pathlib import Path
from subprocess import Popen, PIPE

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedLayout, QStackedWidget, QSizePolicy
)
from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QIcon, QGuiApplication, QPixmap

from Fonction.manipuler_donner import charger


class FondCarte(QLabel):
    def __init__(self, image_path=None, parent=None):
        super().__init__(parent)
        self._image_path = Path(image_path) if image_path else None
        self._pixmap = QPixmap()
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(1, 1)
        self.setAutoFillBackground(True)
        self._charger()

    def _charger(self):
        if not self._image_path:
            return
        p = self._image_path
        if p.exists():
            pix = QPixmap(str(p))
            if not pix.isNull():
                self._pixmap = pix
                return
            # fallback: lecture binaire -> QPixmap.loadFromData
            try:
                data = p.read_bytes()
                pix2 = QPixmap()
                if pix2.loadFromData(data):
                    self._pixmap = pix2
            except Exception:
                pass

    def resizeEvent(self, event):
        self._maj()
        super().resizeEvent(event)

    def showEvent(self, event):
        self._maj()
        super().showEvent(event)

    def _maj(self):
        if self._pixmap.isNull():
            self.setPixmap(QPixmap())
            self.setStyleSheet("background-color: #2b2b2b; color: #aaaaaa;")
            if self._image_path:
                self.setText(self._image_path.name)
            return
        self.setStyleSheet("")
        cible = self.size()
        if cible.width() <= 1 or cible.height() <= 1:
            return
        scaled = self._pixmap.scaled(
            cible,
            Qt.KeepAspectRatioByExpanding,
            Qt.SmoothTransformation,
        )
        x = max(0, (scaled.width() - cible.width()) // 2)
        y = max(0, (scaled.height() - cible.height()) // 2)
        self.setPixmap(scaled.copy(x, y, cible.width(), cible.height()))


class Jeu(QWidget):
    def __init__(self):
        super().__init__()
        # Taille du Widget
        moniteur = QGuiApplication.primaryScreen()
        taille_moniteur = moniteur.size()
        self.setWindowTitle("Biblihothèque de Jeu")
        self.setWindowIcon(QIcon(charger("config_launcher")["icon"]["game"]))
        self.resize(1000, 680)
        self.setMinimumSize(700, 500)
        self.move((taille_moniteur.width() - self.width()) // 2, (taille_moniteur.height() - self.height()) // 2)

        self.cartes = []
        self.index_courant = 0

        # Zone centrale: un seul jeu visible + flèches fixes
        self.zone = QWidget()
        zone_layout = QHBoxLayout(self.zone)
        zone_layout.setContentsMargins(10, 10, 10, 10)
        zone_layout.setSpacing(10)

        self.btn_prec = QPushButton("◀")
        self.btn_prec.setFixedSize(52, 52)
        self.btn_prec.setCursor(Qt.PointingHandCursor)
        self.btn_prec.clicked.connect(self.afficher_precedent)

        self.stack = QStackedWidget()
        self.stack.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.btn_suiv = QPushButton("▶")
        self.btn_suiv.setFixedSize(52, 52)
        self.btn_suiv.setCursor(Qt.PointingHandCursor)
        self.btn_suiv.clicked.connect(self.afficher_suivant)

        style_fleche = """
            QPushButton {
                background-color: rgba(30, 30, 30, 200);
                color: white;
                border: 1px solid #8a8a8a;
                border-radius: 26px;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: rgba(70, 70, 70, 220); }
            QPushButton:pressed { background-color: rgba(50, 50, 50, 220); }
            QPushButton:disabled { color: #777; border-color: #555; background-color: rgba(30,30,30,120); }
        """
        self.btn_prec.setStyleSheet(style_fleche)
        self.btn_suiv.setStyleSheet(style_fleche)

        zone_layout.addWidget(self.btn_prec, 0, Qt.AlignVCenter)
        zone_layout.addWidget(self.stack, 1)
        zone_layout.addWidget(self.btn_suiv, 0, Qt.AlignVCenter)

        self.indicateur = QLabel("")
        self.indicateur.setAlignment(Qt.AlignCenter)
        self.indicateur.setStyleSheet("color: #dddddd; font-size: 12px; padding: 2px;")

        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        main.addWidget(self.zone, 1)
        main.addWidget(self.indicateur)
        self.setLayout(main)

        self.charger_jeux()

    def _mettre_a_jour_navigation(self):
        total = len(self.cartes)
        if total <= 0:
            self.btn_prec.setVisible(False)
            self.btn_suiv.setVisible(False)
            self.indicateur.setText("")
            return
        self.btn_prec.setVisible(total > 1)
        self.btn_suiv.setVisible(total > 1)
        self.btn_prec.setEnabled(self.index_courant > 0)
        self.btn_suiv.setEnabled(self.index_courant < total - 1)
        self.indicateur.setText(f"{self.index_courant + 1} / {total}")

    def afficher_precedent(self):
        if self.index_courant > 0:
            self.index_courant -= 1
            self.stack.setCurrentIndex(self.index_courant)
            self._mettre_a_jour_navigation()

    def afficher_suivant(self):
        if self.index_courant < len(self.cartes) - 1:
            self.index_courant += 1
            self.stack.setCurrentIndex(self.index_courant)
            self._mettre_a_jour_navigation()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Left, Qt.Key_PageUp):
            self.afficher_precedent()
            return
        if event.key() in (Qt.Key_Right, Qt.Key_PageDown):
            self.afficher_suivant()
            return
        super().keyPressEvent(event)

    def charger_jeux(self):
        pref = charger("preference")
        export_dir = pref.get("dossier_export") if pref else None
        if not export_dir:
            msg = QLabel("Aucun dossier d'export configuré.")
            msg.setAlignment(Qt.AlignCenter)
            self.stack.addWidget(msg)
            self._mettre_a_jour_navigation()
            return

        lib = Path(export_dir)
        if not lib.exists():
            msg = QLabel(f"Dossier introuvable : {lib}")
            msg.setAlignment(Qt.AlignCenter)
            self.stack.addWidget(msg)
            self._mettre_a_jour_navigation()
            return

        dossiers = sorted(
            [i for i in lib.iterdir() if i.is_dir() and i.name.lower() not in ("_engine", "old_engine")],
            key=lambda p: p.name.lower(),
        )
        for dossier in dossiers:
            liste_data = self.extraire_donnees(dossier)
            if liste_data[3] is None:
                continue
            carte = self.creer_carte(liste_data, dossier)
            self.cartes.append(carte)
            self.stack.addWidget(carte)

        if not self.cartes:
            msg = QLabel("Aucun jeu exporté trouvé.")
            msg.setAlignment(Qt.AlignCenter)
            self.stack.addWidget(msg)
        else:
            self.index_courant = 0
            self.stack.setCurrentIndex(0)

        self._mettre_a_jour_navigation()

    def extraire_donnees(self, dossier):
        # liste_data: [0]=description.txt, [1]=crédits.txt, [2]=image, [3]=executable
        liste_data = ["", "", None, None]
        dossier = Path(dossier)

        def lire_txt(path):
            try:
                return Path(path).read_text(encoding="utf-8", errors="replace").strip()
            except Exception:
                try:
                    return Path(path).read_text(encoding="latin-1", errors="replace").strip()
                except Exception:
                    return ""

        fichiers = []
        try:
            fichiers = [p for p in sorted(dossier.rglob("*")) if p.is_file()]
        except Exception:
            fichiers = []

        images = []
        for fichier in fichiers:
            try:
                rel = fichier.relative_to(dossier)
            except Exception:
                rel = Path(fichier.name)
            # ignorer le moteur embarqué
            if "_engine" in rel.parts:
                continue

            nom = fichier.name.lower()
            suffix = fichier.suffix.lower()

            if nom == "description.txt" and not liste_data[0]:
                liste_data[0] = lire_txt(fichier)
            elif nom in ("crédits.txt", "credits.txt", "credit.txt") and not liste_data[1]:
                liste_data[1] = lire_txt(fichier)
            elif suffix in (".png", ".jpg", ".jpeg", ".bmp", ".webp"):
                images.append(fichier)
            elif suffix in (".sh", ".bat") and liste_data[3] is None:
                # privilégier le script à la racine du jeu
                if len(rel.parts) == 1:
                    liste_data[3] = fichier
                elif liste_data[3] is None:
                    liste_data[3] = fichier

        # si on a trouvé un script racine plus tard, on a déjà pris le premier; refaire choix propre
        scripts_racine = []
        scripts_autres = []
        for fichier in fichiers:
            if not fichier.is_file():
                continue
            try:
                rel = fichier.relative_to(dossier)
            except Exception:
                rel = Path(fichier.name)
            if "_engine" in rel.parts:
                continue
            if fichier.suffix.lower() in (".sh", ".bat"):
                if len(rel.parts) == 1:
                    scripts_racine.append(fichier)
                else:
                    scripts_autres.append(fichier)
        if scripts_racine:
            liste_data[3] = scripts_racine[0]
        elif scripts_autres:
            liste_data[3] = scripts_autres[0]

        # choisir image: préférer icon/cover/screenshot, sinon première
        if images:
            def score_img(p):
                n = p.name.lower()
                s = 10
                if "cover" in n or "jaquette" in n:
                    s = 0
                elif "screenshot" in n or "screen" in n:
                    s = 1
                elif "icon" in n:
                    s = 2
                # préférer images dans data/
                try:
                    rel = p.relative_to(dossier)
                    if "data" in rel.parts:
                        s -= 1
                except Exception:
                    pass
                return s
            images.sort(key=score_img)
            liste_data[2] = images[0]

        # fallback description: premier txt utile
        if not liste_data[0]:
            for fichier in fichiers:
                try:
                    rel = fichier.relative_to(dossier)
                except Exception:
                    rel = Path(fichier.name)
                if "_engine" in rel.parts:
                    continue
                if fichier.suffix.lower() == ".txt":
                    nom = fichier.name.lower()
                    if nom not in ("crédits.txt", "credits.txt", "credit.txt"):
                        txt = lire_txt(fichier)
                        if txt:
                            liste_data[0] = txt
                            break

        return liste_data

    def _detecter_os(self, dossier, executable=None):
        info = self._info_moteur(dossier)
        return info.get("os") or "Inconnu"

    def _info_moteur(self, dossier):
        dossier = Path(dossier)
        fichier_jeu = self._trouver_fichier_jeu(dossier)
        moteur = self._trouver_moteur(dossier, fichier_jeu)
        info = {"os": None, "version": None, "icone": None}
        nom_source = ""
        if moteur:
            nom_source = moteur.parent.name.lower()
            exe_nom = moteur.name.lower()
            if nom_source.endswith("w") or exe_nom.endswith(".exe"):
                info["os"] = "Windows"
                info["icone"] = "windows"
            elif nom_source.endswith("l"):
                info["os"] = "Linux"
                info["icone"] = "linux"
        if not nom_source:
            nom_source = dossier.name.lower()

        txt_hint = nom_source
        # compléter depuis script
        if dossier.exists():
            for pat in ("*.sh", "*.bat", "*.desktop"):
                for p in dossier.glob(pat):
                    try:
                        txt_hint += "\n" + p.read_text(encoding="utf-8", errors="ignore").lower()
                    except Exception:
                        pass

        t = txt_hint.lower().replace("\\", "/")
        import re
        if not info["version"]:
            m = re.search(r"engine-([245])x?([lw])\b", t)
            if m:
                info["version"] = m.group(1) + "x"
                if not info["os"]:
                    info["os"] = "Windows" if m.group(2) == "w" else "Linux"
                    info["icone"] = "windows" if m.group(2) == "w" else "linux"
            else:
                m = re.search(r"engine-3([lw])\b", t)
                if m:
                    info["version"] = "3x"
                    if not info["os"]:
                        info["os"] = "Windows" if m.group(1) == "w" else "Linux"
                        info["icone"] = "windows" if m.group(1) == "w" else "linux"
                elif "range" in t:
                    info["version"] = "Range"
                else:
                    for v in ("2x", "3x", "4x", "5x"):
                        if v in t:
                            info["version"] = v
                            break

        if info["version"] == "Range":
            info["icone"] = "range"
        elif not info["icone"]:
            # fallback par OS
            if info["os"] == "Windows":
                info["icone"] = "windows"
            elif info["os"] == "Linux":
                info["icone"] = "linux"

        if not info["os"]:
            # dernier fallback script
            for p in dossier.iterdir() if dossier.exists() else []:
                if p.is_file() and p.suffix.lower() == ".bat":
                    info["os"] = "Windows"
                    info["icone"] = "windows"
                    break
                if p.is_file() and p.suffix.lower() == ".sh":
                    try:
                        txt = p.read_text(encoding="utf-8", errors="ignore").lower()
                    except Exception:
                        txt = ""
                    if ".exe" in txt or "wine" in txt:
                        info["os"] = "Windows"
                        info["icone"] = "windows"
                    else:
                        info["os"] = "Linux"
                        info["icone"] = "linux"
                    break
        return info

    def creer_carte(self, liste_data, nom_dossier):
        carte = QWidget()
        carte.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        stack = QStackedLayout(carte)
        stack.setStackingMode(QStackedLayout.StackAll)
        stack.setContentsMargins(0, 0, 0, 0)

        # [2] image de fond adaptée à la fenêtre/carte
        fond = FondCarte(liste_data[2])
        fond.setMinimumSize(1, 1)
        stack.addWidget(fond)

        # Overlay par-dessus le fond
        overlay = QWidget()
        overlay.setAttribute(Qt.WA_StyledBackground, True)
        overlay.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        overlay.setStyleSheet("background: transparent;")
        ov = QVBoxLayout(overlay)
        ov.setContentsMargins(20, 20, 20, 18)
        ov.setSpacing(10)

        # Titre du jeu (haut gauche) + badge OS/version (haut droite)
        dossier = Path(nom_dossier)
        fichier_jeu = self._trouver_fichier_jeu(dossier)
        nom_jeu = fichier_jeu.stem if fichier_jeu else dossier.name
        info_moteur = self._info_moteur(dossier)
        os_nom = info_moteur.get("os") or "Inconnu"
        version = info_moteur.get("version")
        icone_cle = info_moteur.get("icone")

        top = QHBoxLayout()
        top.setSpacing(10)
        titre = QLabel(nom_jeu)
        titre.setStyleSheet(
            "color: white; background-color: rgba(0, 0, 0, 120);"
            "font-size: 22px; font-weight: bold; padding: 8px 12px; border-radius: 4px;"
        )
        titre.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        top.addWidget(titre, 0, Qt.AlignLeft | Qt.AlignTop)
        top.addStretch()

        badge = QWidget()
        badge.setAttribute(Qt.WA_StyledBackground, True)
        badge.setStyleSheet("background-color: rgba(0, 0, 0, 140); border-radius: 6px;")
        badge_l = QHBoxLayout(badge)
        badge_l.setContentsMargins(8, 6, 10, 6)
        badge_l.setSpacing(8)

        icone_label = QLabel()
        icone_label.setFixedSize(22, 22)
        icone_label.setStyleSheet("background: transparent;")
        icone_path = None
        try:
            icons = charger("config_launcher").get("icon", {})
            if icone_cle:
                icone_path = icons.get(icone_cle)
        except Exception:
            icone_path = None
        if icone_path and Path(icone_path).exists():
            pix = QPixmap(str(icone_path))
            if not pix.isNull():
                icone_label.setPixmap(pix.scaled(22, 22, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        badge_l.addWidget(icone_label, 0, Qt.AlignVCenter)

        txt_badge = os_nom if not version else f"{os_nom} | {version}"
        badge_txt = QLabel(txt_badge)
        badge_txt.setStyleSheet("color: white; background: transparent; font-size: 12px; font-weight: bold;")
        badge_l.addWidget(badge_txt, 0, Qt.AlignVCenter)

        top.addWidget(badge, 0, Qt.AlignRight | Qt.AlignTop)
        ov.addLayout(top)

        ov.addStretch(1)

        # [0] et [1] : infos fichiers txt, milieu-bas, par-dessus [2]
        infos = QWidget()
        infos.setAttribute(Qt.WA_StyledBackground, True)
        infos.setStyleSheet("background-color: rgba(0, 0, 0, 150); border-radius: 6px;")
        infos_layout = QHBoxLayout(infos)
        infos_layout.setContentsMargins(14, 12, 14, 12)
        infos_layout.setSpacing(18)

        bloc_desc = QVBoxLayout()
        lbl_desc_titre = QLabel("Description")
        lbl_desc_titre.setStyleSheet("color: #f0f0f0; background: transparent; font-weight: bold; font-size: 13px;")
        txt_desc = (liste_data[0] or "").strip() or "Aucune description."
        desc = QLabel(txt_desc)
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        desc.setStyleSheet("color: white; background: transparent; font-size: 12px;")
        desc.setMinimumHeight(60)
        desc.setMaximumHeight(140)
        desc.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bloc_desc.addWidget(lbl_desc_titre)
        bloc_desc.addWidget(desc)
        bloc_desc.addStretch()

        bloc_credits = QVBoxLayout()
        lbl_credits_titre = QLabel("Crédits")
        lbl_credits_titre.setStyleSheet("color: #f0f0f0; background: transparent; font-weight: bold; font-size: 13px;")
        txt_credits = (liste_data[1] or "").strip() or "Aucun crédit."
        credits = QLabel(txt_credits)
        credits.setWordWrap(True)
        credits.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        credits.setStyleSheet("color: #dddddd; background: transparent; font-size: 12px;")
        credits.setMinimumHeight(60)
        credits.setMaximumHeight(140)
        credits.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bloc_credits.addWidget(lbl_credits_titre)
        bloc_credits.addWidget(credits)
        bloc_credits.addStretch()

        infos_layout.addLayout(bloc_desc, 2)
        infos_layout.addLayout(bloc_credits, 1)
        ov.addWidget(infos)

        # [3] bouton de lancement, bas centre, par-dessus [2]
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        nom_bouton = Path(liste_data[3]).stem
        bouton = QPushButton(f"Jouer : {nom_bouton}")
        bouton.setMinimumSize(200, 42)
        bouton.setCursor(Qt.PointingHandCursor)
        bouton.setStyleSheet(
            "QPushButton { background-color: rgba(30, 30, 30, 210); color: white; "
            "border: 1px solid #9a9a9a; border-radius: 6px; font-size: 14px; font-weight: bold; padding: 6px 18px; }"
            "QPushButton:hover { background-color: rgba(70, 140, 70, 230); border-color: #cfcfcf; }"
            "QPushButton:pressed { background-color: rgba(50, 110, 50, 230); }"
        )
        bouton.clicked.connect(lambda checked, f=liste_data[3]: self.lancer_jeu(f))
        btn_row.addWidget(bouton)
        btn_row.addStretch()
        ov.addLayout(btn_row)

        stack.addWidget(overlay)
        stack.setCurrentWidget(overlay)
        return carte

    def _trouver_fichier_jeu(self, dossier_jeu):
        data_dir = Path(dossier_jeu) / "data"
        candidats = []
        if data_dir.exists():
            candidats.extend(sorted(data_dir.glob("*.blend")))
            candidats.extend(sorted(data_dir.glob("*.range")))
        if not candidats:
            candidats.extend(sorted(Path(dossier_jeu).glob("*.blend")))
            candidats.extend(sorted(Path(dossier_jeu).glob("*.range")))
        return candidats[0] if candidats else None

    def _trouver_moteur(self, dossier_jeu, fichier_jeu):
        dossier_jeu = Path(dossier_jeu)
        export_root = dossier_jeu.parent
        engine_root = export_root / "_engine"
        if not engine_root.exists():
            return None
        nom_fichier = fichier_jeu.name.lower() if fichier_jeu else ""
        is_range = nom_fichier.endswith(".range")
        noms = ["RangeRuntime", "RangeRuntime.exe"] if is_range else ["blenderplayer", "blenderplayer.exe"]
        candidats = []
        for nom in noms:
            candidats.extend([p for p in engine_root.rglob(nom) if p.is_file()])
        if not candidats:
            return None

        # hints depuis script exporté (le plus fiable)
        hints = []
        for pat in ("*.sh", "*.bat", "*.desktop"):
            for p in dossier_jeu.glob(pat):
                try:
                    txt = p.read_text(encoding="utf-8", errors="ignore").lower().replace("\\", "/")
                except Exception:
                    continue
                hints.append(txt)
        hint_txt = "\n".join(hints)

        import re
        def version_tags(texte):
            t = (texte or "").lower()
            tags = set()
            for tag in ("2x", "3x", "4x", "5x", "range"):
                if tag in t:
                    tags.add(tag)
            m = re.search(r"engine-([245])([lw])\b", t)
            if m:
                tags.add(m.group(1) + "x")
            m = re.search(r"engine-3([lw])\b", t)
            if m:
                tags.add("3x")
            return tags

        hint_tags = version_tags(hint_txt)
        name_tags = version_tags(dossier_jeu.name.lower())

        def score(p):
            s = 0
            sp = str(p).lower().replace("\\", "/")
            parent = p.parent.name.lower()
            p_tags = version_tags(parent + " " + sp)

            if platform.system() == "Linux" and p.suffix.lower() != ".exe":
                s -= 3
            if platform.system() == "Windows" and p.suffix.lower() == ".exe":
                s -= 3

            # priorité: moteur explicitement cité dans le script
            if parent and parent in hint_txt:
                s -= 40
            if str(p).lower() in hint_txt:
                s -= 40

            if hint_tags:
                if p_tags & hint_tags:
                    s -= 20
                else:
                    s += 20

            if name_tags:
                if p_tags & name_tags:
                    s -= 8
                elif not hint_tags:
                    s += 8

            if parent.startswith("engine-"):
                s -= 1
            return s

        candidats.sort(key=score)
        return candidats[0]

    @Slot()
    def lancer_jeu(self, exe):
        """print(exe)
        run(["/bin/bash", str(exe)], check=True)
        """
        print(f"Tentative de lancement: {exe}")
        try:
            # Vérifier si le fichier existe et est exécutable
            if not exe.exists():
                print(f"Erreur: Le fichier {exe} n'existe pas")
                return
                
            # Rendre le fichier exécutable
            exe.chmod(0o755)
            
            # Lancer le script en spécifiant explicitement le shell
            if platform.system() == "Windows":
                Popen([str(exe)])
            else:
                Popen(
                    ['/bin/bash', str(exe)],
                    stdin=PIPE,
                    stdout=PIPE,
                    stderr=PIPE,
                    start_new_session=True,
                    )
            
        except Exception as e:
            print(f"Erreur lors du lancement du jeu: {e}")
            print("Assurez-vous que le fichier est un script shell valide et qu'il a les permissions d'exécution.")
            # Essayer d'ouvrir le fichier avec l'application par défaut
            import os
            os.system(f'xdg-open "{exe}"')
