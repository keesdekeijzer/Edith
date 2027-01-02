import datetime
import os
import re
import shutil
import sys

from PyQt6 import QtWidgets
from PyQt6.QtWidgets import QApplication, QCheckBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QToolBar, QVBoxLayout, QWidget
from bs4 import BeautifulSoup
from charset_normalizer import detect
from markdown import markdown
import yaml
from PyQt6.QtGui import QAction, QColor, QFont, QIntValidator, QTextCharFormat, QTextCursor
from code_editor import CodeEditor
from config import FRONTMATTER_TEXT, FRONTMATTER_TEXT_EPUB, font_sizes
from css_bewerken import CssBewerken
from frontmatter_window import FrontmatterWindow
from help_window import HelpWindow
from highlighter_html import HtmlHighlighter
from highlighter_markdown import MarkdownHighlighter
from highlighter_python import PythonHighlighter
from keuze_teksten_inhoud import keuze_teksten_inhoud, keuze_teksten_naam
# Import the styles from styles.py  
from markdown_renderer import render_markdown
from memo import Memo
from memolijst import MemoLijst
import my_constants
from outline_panel import OutlinePanel
import styles
from PyQt6.QtWebEngineWidgets import QWebEngineView

from tabvenster_keuzeteksten import TabVenster
from teksten_menu import menu_teksten_nl, menu_teksten_en, menu_teksten_de
from teksten_meldingen import meldingen_nl, meldingen_en, meldingen_de
from keuze_teksten import keuze_teksten_nl, keuze_teksten_en, keuze_teksten_de
from utils import icon_from_text

from spellcheck import SpellChecker
from PyQt6.QtCore import QRegularExpression, QUrl, Qt

from PyQt6.QtCore import QSettings, QStandardPaths

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from langdetect import detect, LangDetectException

class Markdown_Editor_Menu(QMainWindow):
    def __init__(self):
        super().__init__()

        self.settings = QSettings("Edith", "Edith Markdown Editor")  # Application name and organization

        self.mijn_configuratie = self.load_config()

        self.unsaved_changes = False
        self.current_path = None  # pad naar het huidige bestand
        
        
        self.mijn_css_configuratie = self.load_css_config()  # Load configuration from css_config.yaml
        
        self.preview_stijl = {
            "voorgrondkleur": self.mijn_css_configuratie.get("foreground_color", "#47256D"),
            "achtergrondkleur": self.mijn_css_configuratie.get("background_color", "#FFFFFF")
        }

        self.zoek_suggesties = my_constants.ZOEK_SUGGESTIES
        
        # colormode
        if self.mijn_configuratie["darkmode"] == "light":
            self.lichte_modus()
            self.color_mode = "light"
        elif self.mijn_configuratie["darkmode"] == "dark":
            self.donkere_modus()
            self.color_mode = "dark"
        else:
            self.blauwe_modus()
            self.color_mode = "blue"

        # taal
        self.taal = self.mijn_configuratie.get("language", "nl")
        if self.taal == "nl":
            self.taal = "nl"
        elif self.taal == "de":
            self.taal = "de"
        else:
            self.taal = "en"

        self.actie = {}

        self.keuze_teksten_naam = keuze_teksten_naam
        self.keuze_teksten_inhoud = keuze_teksten_inhoud
        self.opslaglocatie_keuze_teksten = self.mijn_configuratie.get("opslaglocatie_keuze_teksten", "/home/kees/Data/keuze_teksten")
        self.config_keuze_teksten = self.load_config_keuze_teksten()

        for i in range(10):            
            if f"keuze_{i + 1}" in self.config_keuze_teksten:
                ki = self.config_keuze_teksten[f"keuze_{i + 1}"]  # inhoud van de keuze tekst
                kz = ki[:20] + "..." if len(ki) > 20 else ki  # naam van de keuze tekst (eerste 20 tekens)
            else: 
                ki = self.keuze_teksten_inhoud.get(f"Keuze {i + 1}", f"Keuze {i + 1}")   # inhoud van de keuze tekst
                kz = self.keuze_teksten_naam.get(f"Keuze {i + 1}", f"Keuze {i + 1}")   # naam van de keuze tekst (eerste 20 tekens)
            self.keuze_teksten_naam[f"Keuze {i + 1}"] = kz  # naam van de keuze tekst (eerste 20 tekens)
            self.keuze_teksten_inhoud[f"Keuze {i + 1}"] = ki  # inhoud van de keuze tekst

        # Toolbar aanmaken        
        self.toolbar = QToolBar("Mijn toolbar", self)        
        self.addToolBar(self.toolbar)

        self.toolbar.setStyleSheet(styles.toolbar_style)

        self.meldingen = {}
        self.menu_teksten = {}

        if self.taal == "en":
            self.menu_teksten = menu_teksten_en
            self.meldingen = meldingen_en
        elif self.taal == "de":
            self.menu_teksten = menu_teksten_de
            self.meldingen = meldingen_de
        else:
            self.menu_teksten = menu_teksten_nl
            self.meldingen = meldingen_nl

        self.keuze_teksten = {}

        if self.taal == "en":
            self.keuze_teksten = keuze_teksten_en
        elif self.taal == "de":
            self.keuze_teksten = keuze_teksten_de
        else:
            self.keuze_teksten = keuze_teksten_nl

        # Acties (knoppen) maken        
        actie_datum = QAction(self.menu_teksten["Datum"], self)        
        actie_datum.triggered.connect(self.datum)
        self.toolbar.addAction(actie_datum)

        actie_tijd = QAction(self.menu_teksten["Tijd"], self)        
        actie_tijd.triggered.connect(self.tijd)
        self.toolbar.addAction(actie_tijd)

        actie_md_link = QAction(self.menu_teksten["md link"], self)
        actie_md_link.triggered.connect(self.md_link)
        self.toolbar.addAction(actie_md_link)

        actie_md_afbeelding = QAction(self.menu_teksten["md afbeelding"], self)
        actie_md_afbeelding.triggered.connect(self.md_afbeelding)
        self.toolbar.addAction(actie_md_afbeelding)

        actie_frontmatter = QAction(self.menu_teksten["Frontmatter"], self)
        actie_frontmatter.triggered.connect(self.frontmatter)
        self.toolbar.addAction(actie_frontmatter)

        actie_frontmatter_epub = QAction(self.menu_teksten["Frontmatter epub"], self)
        actie_frontmatter_epub.triggered.connect(self.frontmatter_epub)
        self.toolbar.addAction(actie_frontmatter_epub)

        actie_versleutel = QAction(self.menu_teksten["Versleutel Bestand"], self)
        actie_versleutel.triggered.connect(self.versleutelen)
        self.toolbar.addAction(actie_versleutel)

        actie_ontsleutel = QAction(self.menu_teksten["Ontsleutel Bestand"], self)
        actie_ontsleutel.triggered.connect(self.ontsleutelen)
        self.toolbar.addAction(actie_ontsleutel)

        actie_memo = QAction(self.menu_teksten["Memo"], self)
        actie_memo.triggered.connect(self.memo)
        self.toolbar.addAction(actie_memo)

        actie_memolijst = QAction(self.menu_teksten["Memolijst"], self)
        actie_memolijst.triggered.connect(self.memolijst)
        self.toolbar.addAction(actie_memolijst)

        # Central widget        
        self.editor = CodeEditor()  
        container = QWidget()

        self.layout = QVBoxLayout(container)
        self.h_layout = QHBoxLayout()
        self.layout.addLayout(self.h_layout)   

        self.setCentralWidget(container)


        self.maak_menu_punt("nieuw_actie", self.menu_teksten["Nieuw"], "Ctrl+N", self.nieuw)
        
        self.maak_menu_punt("openen_actie", self.menu_teksten["Openen"], "Ctrl+O", self.openen)

        self.maak_menu_punt("invoegen_actie", self.menu_teksten["Invoegen"], "", self.invoegen)

        self.maak_menu_punt("opslaan_actie", self.menu_teksten["Opslaan"], "Ctrl+S", self.opslaan)

        self.maak_menu_punt("opslaan_als_actie", self.menu_teksten["Opslaan als"], "Ctrl+Alt+S", self.opslaan_als)

        self.maak_menu_punt("selectie_opslaan_als_actie", self.menu_teksten["Selectie opslaan als"], "Ctrl+Alt+T", self.selectie_opslaan_als)

        self.maak_menu_punt("importeer_pdf_als_tekst_actie", self.menu_teksten["Importeer pdf als tekst"], "", self.import_pdf_as_text)

        self.maak_menu_punt("importeer_pdf_als_md_actie", self.menu_teksten["Importeer pdf als markdown"], "", self.import_pdf_as_md)

        self.maak_menu_punt("importeer_epub_actie", self.menu_teksten["Importeer ePub"], "Alt+E", self.import_epub)

        self.maak_menu_punt("export_pdf_actie", self.menu_teksten["Exporteer als PDF"], "", self.export_pdf)

        self.maak_menu_punt("export_word_actie", self.menu_teksten["Exporteer naar Word"], "", self.export_word)

        self.maak_menu_punt("export_epub_actie", self.menu_teksten["Exporteer naar ePub"], "", self.export_epub)

        self.maak_menu_punt("export_txt_actie", self.menu_teksten["Exporteer als tekst"], "", self.export_txt)

        self.maak_menu_punt("export_txt_per_hoofdstuk_actie", self.menu_teksten["Exporteer als tekstbestand per hoofdstuk"], "", self.export_txt_per_chapter)

        self.maak_menu_punt("epub_tts_teksten_actie", self.menu_teksten["Exporteer ePub naar TTS-teksten"], "Alt+Ctrl+E", self.export_epub_to_tts_texts)        

        self.maak_menu_punt("afsluiten_actie", self.menu_teksten["Afsluiten"], "Ctrl+Q", self.afsluiten)

        self.maak_menu_punt("kopieren_actie", self.menu_teksten["Kopieren"], "Ctrl+C", self.kopieren)

        self.maak_menu_punt("plakken_actie", self.menu_teksten["Plakken"], "Ctrl+V", self.plakken)

        self.maak_menu_punt("knippen_actie", self.menu_teksten["Knippen"], "Ctrl+X", self.knippen)

        self.maak_menu_punt("alles_selecteren_actie", self. menu_teksten["Alles selecteren"], "Ctrl+A", self.alles_selecteren)

        self.maak_menu_punt("ongedaan_maken_actie", self.menu_teksten["Ongedaan maken"], "Ctrl+Z", self.ongedaan_maken)

        self.maak_menu_punt("opnieuw_doen_actie", self.menu_teksten["Opnieuw doen"], "Ctrl+R", self.opnieuw_doen)

        self.maak_menu_punt("normaliseren_actie", self.menu_teksten["Normaliseren"], "Alt+N", self.normaliseren)

        self.maak_menu_punt("geen_hoofdletters_actie", self.menu_teksten["Geen hoofdletters"], "Alt+U", self.geen_hoofdletters)

        self.maak_menu_punt("hoofdletters_actie", self.menu_teksten["Hoofdletters"], "", self.hoofdletters)

        self.maak_menu_punt("schrift_actie", self.menu_teksten["Schrift"], "Alt+S", self.schrift)

        self.maak_menu_punt("spellcheck_actie", self.menu_teksten["Spelling controleren"], "F7", self.spellcheck)

        self.maak_menu_punt("woorden_vervangen_actie", self.menu_teksten["Woorden vervangen"], "", self.woorden_vervangen)

        self.maak_menu_punt("romeinse_cijfers_vervangen_actie", self.menu_teksten["Romeinse cijfers vervangen"], "Alt+R", self.romeinse_cijfers_vervangen)

        self.maak_menu_punt("alle_romeinse_cijfers_vervangen_actie", self.menu_teksten["Alle Romeinse cijfers vervangen"], "", self.alle_romeinse_cijfers_vervangen)

        self.maak_menu_punt("hoofdstukken_maken_cijfers_actie", self.menu_teksten["Hoofdstukken maken (cijfers)"], "", self.hoofdstukken_maken_cijfers)

        self.maak_menu_punt("hoofdstukken_maken_regels_actie", self.menu_teksten["Hoofdstukken maken (regels)"], "", self.hoofdstukken_maken_regels)

        self.maak_menu_punt("hoofdstukken_maken_streepjes_actie", self.menu_teksten["Hoofdstukken maken (streepjes)"], "", self.hoofdstukken_maken_streepjes)
        
        self.maak_menu_punt("asterisken_verwijderen_actie", self.menu_teksten["Asterisken verwijderen"], "", self.asterisken_verwijderen)

        self.maak_menu_punt("afbeeldingen_verwijderen_actie", self.menu_teksten["Afbeeldingen verwijderen"], "", self.afbeeldingen_verwijderen)

        self.maak_menu_punt("lichte_modus_actie", self.menu_teksten["Lichte modus"], "", self.lichte_modus)

        self.maak_menu_punt("donkere_modus_actie", self.menu_teksten["Donkere modus"], "", self.donkere_modus)

        self.maak_menu_punt("blauwe_modus_actie", self.menu_teksten["Blauwe modus"], "", self.blauwe_modus)

        self.maak_menu_punt("font_actie", self.menu_teksten["Font"], "", self.font)

        self.maak_menu_punt("favoriete_font_actie", self.menu_teksten["Favoriete font"], "", self.favoriete_font)

        self.maak_menu_punt("naar_begin_actie", self.menu_teksten["Naar begin"], "Ctrl+Home", self.naar_begin)

        self.maak_menu_punt("naar_einde_actie", self.menu_teksten["Naar einde"], "Ctrl+End", self.naar_einde)

        self.maak_menu_punt("naar_begin_regel_actie", self.menu_teksten["Naar begin regel"], "Ctrl+[", self.naar_begin_regel)
        
        self.maak_menu_punt("naar_einde_regel_actie", self.menu_teksten["Naar einde regel"], "Ctrl+]", self.naar_einde_regel)

        self.maak_menu_punt("datum_actie", self.menu_teksten["Datum"], "Alt+D", self.datum)

        self.maak_menu_punt("tijd_actie", self.menu_teksten["Tijd"], "Alt+T", self.tijd)

        self.maak_menu_punt("md_link_actie", self.menu_teksten["md link"], "Alt+L", self.md_link)

        self.maak_menu_punt("md_afbeelding_actie", self.menu_teksten["md afbeelding"], "Alt+A", self.md_afbeelding)

        self.maak_menu_punt("paragraafteken_invoegen_actie", self.menu_teksten["Paragraafteken invoegen"], "Alt+P", self.paragraafteken_invoegen)

        self.maak_menu_punt("frontmatter_actie", self.menu_teksten["Frontmatter"], "Alt+F", self.frontmatter_popup)

        self.maak_menu_punt("memo_actie", self.menu_teksten["Memo"], "", self.memo)

        self.maak_menu_punt("memolijst_actie", self.menu_teksten["Memolijst"], "", self.memolijst)

        self.maak_menu_punt("configuratie_bewerken_actie", self.menu_teksten["Configuratie bewerken"], "", self.configuratie_bewerken)

        self.maak_menu_punt("keuzeteksten_bewerken_actie", self.menu_teksten["Keuzeteksten bewerken"], "", self.keuzeteksten_bewerken)

        self.maak_menu_punt("over_actie", self.menu_teksten["Over Edith"], "", self.over)

        self.maak_menu_punt("help_actie", self.menu_teksten["Help"], "F1", self.edith_help)

        self.maak_menu_punt("keuzetekst1_actie", self.keuze_teksten_naam["Keuze 1"], "Alt+1", self.keuze_1)

        self.maak_menu_punt("keuzetekst2_actie", self.keuze_teksten_naam["Keuze 2"], "Alt+2", self.keuze_2)

        self.maak_menu_punt("keuzetekst3_actie", self.keuze_teksten_naam["Keuze 3"], "Alt+3", self.keuze_3)

        self.maak_menu_punt("keuzetekst4_actie", self.keuze_teksten_naam["Keuze 4"], "Alt+4", self.keuze_4)

        self.maak_menu_punt("keuzetekst5_actie", self.keuze_teksten_naam["Keuze 5"], "Alt+5", self.keuze_5)

        self.maak_menu_punt("keuzetekst6_actie", self.keuze_teksten_naam["Keuze 6"], "Alt+6", self.keuze_6)

        self.maak_menu_punt("keuzetekst7_actie", self.keuze_teksten_naam["Keuze 7"], "Alt+7", self.keuze_7)

        self.maak_menu_punt("keuzetekst8_actie", self.keuze_teksten_naam["Keuze 8"], "Alt+8", self.keuze_8)

        self.maak_menu_punt("keuzetekst9_actie", self.keuze_teksten_naam["Keuze 9"], "Alt+9", self.keuze_9)

        self.maak_menu_punt("keuzetekst10_actie", self.keuze_teksten_naam["Keuze 10"], "Alt+0", self.keuze_10)

        self.maak_menu_punt("versleutel_actie", self.menu_teksten["Versleutel Bestand"], "", self.versleutelen)

        self.maak_menu_punt("ontsleutel_actie", self.menu_teksten["Ontsleutel Bestand"], "", self.ontsleutelen)

        # themes ?

        bestand_menu = self.menuBar().addMenu(self.menu_teksten["Bestand"])        
        bestand_menu.addAction(self.actie["nieuw_actie"])        
        bestand_menu.addAction(self.actie["openen_actie"])
        bestand_menu.addAction(self.actie["invoegen_actie"])
        bestand_menu.addAction(self.actie["opslaan_actie"]) 
        bestand_menu.addAction(self.actie["opslaan_als_actie"])
        bestand_menu.addAction(self.actie["selectie_opslaan_als_actie"])
        bestand_menu.addSeparator()
        bestand_menu.addAction(self.actie["importeer_pdf_als_tekst_actie"])
        bestand_menu.addAction(self.actie["importeer_pdf_als_md_actie"])
        bestand_menu.addAction(self.actie["importeer_epub_actie"])
        bestand_menu.addSeparator()
        bestand_menu.addAction(self.actie["export_pdf_actie"])
        bestand_menu.addAction(self.actie["export_word_actie"])
        bestand_menu.addAction(self.actie["export_epub_actie"])
        bestand_menu.addAction(self.actie["export_txt_actie"])
        bestand_menu.addAction(self.actie["export_txt_per_hoofdstuk_actie"])
        bestand_menu.addAction(self.actie["epub_tts_teksten_actie"])
        bestand_menu.addSeparator()
        bestand_menu.addAction(self.actie["afsluiten_actie"])

        bewerken_menu = self.menuBar().addMenu(self.menu_teksten["Bewerken"])
        bewerken_menu.addAction(self.actie["kopieren_actie"])
        bewerken_menu.addAction(self.actie["knippen_actie"])
        bewerken_menu.addAction(self.actie["plakken_actie"])
        bewerken_menu.addSeparator()
        bewerken_menu.addAction(self.actie["alles_selecteren_actie"])
        bewerken_menu.addAction(self.actie["ongedaan_maken_actie"])
        bewerken_menu.addAction(self.actie["opnieuw_doen_actie"])
        bewerken_menu.addSeparator()
        bewerken_menu.addAction(self.actie["normaliseren_actie"])
        bewerken_menu.addAction(self.actie["geen_hoofdletters_actie"])
        bewerken_menu.addAction(self.actie["hoofdletters_actie"])
        bewerken_menu.addAction(self.actie["schrift_actie"])
        bewerken_menu.addSeparator()
        bewerken_menu.addAction(self.actie["spellcheck_actie"])
        bewerken_menu.addAction(self.actie["woorden_vervangen_actie"])
        bewerken_menu.addSeparator()
        bewerken_menu.addAction(self.actie["romeinse_cijfers_vervangen_actie"])
        bewerken_menu.addAction(self.actie["alle_romeinse_cijfers_vervangen_actie"])
        bewerken_menu.addSeparator()
        bewerken_menu.addAction(self.actie["hoofdstukken_maken_cijfers_actie"])
        bewerken_menu.addAction(self.actie["hoofdstukken_maken_regels_actie"])
        bewerken_menu.addAction(self.actie["hoofdstukken_maken_streepjes_actie"])
        bewerken_menu.addSeparator()
        bewerken_menu.addAction(self.actie["frontmatter_actie"])
        bewerken_menu.addSeparator()
        bewerken_menu.addAction(self.actie["asterisken_verwijderen_actie"])
        bewerken_menu.addAction(self.actie["afbeeldingen_verwijderen_actie"])

        beeld_menu = self.menuBar().addMenu(self.menu_teksten["Beeld"])
        beeld_menu.addAction(self.actie["lichte_modus_actie"])
        beeld_menu.addAction(self.actie["donkere_modus_actie"])
        beeld_menu.addAction(self.actie["blauwe_modus_actie"])
        beeld_menu.addSeparator()
        beeld_menu.addAction(self.actie["font_actie"])
        beeld_menu.addAction(self.actie["favoriete_font_actie"])
        
        navigatie_menu = self.menuBar().addMenu(self.menu_teksten["Navigatie"])
        navigatie_menu.addAction(self.actie["naar_begin_actie"])
        navigatie_menu.addAction(self.actie["naar_einde_actie"])
        navigatie_menu.addAction(self.actie["naar_begin_regel_actie"])
        navigatie_menu.addAction(self.actie["naar_einde_regel_actie"])

        invoegen_menu = self.menuBar().addMenu(self.menu_teksten["Invoegen"])
        invoegen_menu.addAction(self.actie["datum_actie"])
        invoegen_menu.addAction(self.actie["tijd_actie"])
        invoegen_menu.addAction(self.actie["md_link_actie"])
        invoegen_menu.addAction(self.actie["md_afbeelding_actie"])
        invoegen_menu.addSeparator()
        invoegen_menu.addAction(self.actie["paragraafteken_invoegen_actie"])

        invoegen_menu = self.menuBar().addMenu(self.menu_teksten["Teksten"])
        invoegen_menu.addAction(self.actie["keuzetekst1_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst2_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst3_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst4_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst5_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst6_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst7_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst8_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst9_actie"])
        invoegen_menu.addAction(self.actie["keuzetekst10_actie"])

        extra_menu = self.menuBar().addMenu(self.menu_teksten["Extra"])
        extra_menu.addAction(self.actie["memo_actie"])
        extra_menu.addAction(self.actie["memolijst_actie"])
        extra_menu.addSeparator()
        extra_menu.addAction(self.actie["configuratie_bewerken_actie"])
        extra_menu.addAction(self.actie["keuzeteksten_bewerken_actie"])
        extra_menu.addSeparator()
        extra_menu.addAction(self.actie["versleutel_actie"])
        extra_menu.addAction(self.actie["ontsleutel_actie"])

        hulp_menu = self.menuBar().addMenu(self.menu_teksten["Help"])
        hulp_menu.addAction(self.actie["over_actie"])
        hulp_menu.addAction(self.actie["help_actie"])
 
        # set style for menubar and menu's
        self.menuBar().setStyleSheet(styles.menuBar_style)

        # menu begin      


        self.v_layout = QVBoxLayout()

        self.inner_h_layout = QHBoxLayout()

        self.file_label = QLabel("?")  # bestandsnaam
        if self.color_mode == "light":
            self.file_label.setStyleSheet(styles.file_label_style_light)
        elif self.color_mode == "dark":
            self.file_label.setStyleSheet(styles.file_label_style_dark)
        else:
            self.file_label.setStyleSheet(styles.file_label_style_blue)
        self.file_label.setMinimumHeight(30)
        self.file_label.setMaximumHeight(60)

        self.inner_h_layout.addWidget(self.file_label, 0)

        self.inner_h_layout.addStretch()

        self.html_btn = QPushButton(self.menu_teksten["HTML opslaan"])
        self.inner_h_layout.addWidget(self.html_btn, 0)

        self.css_btn = QPushButton(self.menu_teksten["CSS"])
        self.inner_h_layout.addWidget(self.css_btn, 0)

        self.v_layout.addLayout(self.inner_h_layout)

        self.lijn = QFrame()
        self.lijn.setFrameShape(QFrame.Shape.HLine)
        self.lijn.setStyleSheet(styles.lijn_style)
        self.v_layout.addWidget(self.lijn)

        self.css_btn.clicked.connect(self.css_actie)

        self.html_btn.clicked.connect(self.html_actie)

        # menu einde

        self.statusBar().showMessage(self.meldingen["Ready"], 3000)

        # ga naar regelnummer
        self.goto_label = QLabel(self.menu_teksten["Ga naar regel:"])
        self.goto_input = QLineEdit()
        self.goto_input.setFixedWidth(100)
        self.goto_input.setStyleSheet(styles.zoekveld_style)
        self.goto_input.setValidator(QIntValidator(1, 99999, self.goto_input))
        self.goto_button = QPushButton(self.menu_teksten["Ga"])
        self.goto_button.clicked.connect(self.goto_regel)
        self.langste_regel_button = QPushButton(self.menu_teksten["Langste regel"])
        self.langste_regel_button.clicked.connect(self.langste_regel)

        # zoek en vervang
        self.find_label = QLabel(self.menu_teksten["Zoeken:"])
        self.completer_zoek = QtWidgets.QCompleter(self.zoek_suggesties)
        self.find_input = QLineEdit()
        self.find_input.setStyleSheet(styles.zoekveld_style)
        self.find_input.setCompleter(self.completer_zoek)
        self.find_action = QAction(icon_from_text("\U0000232B"), "Wissen", self.find_input)
        self.find_action.triggered.connect(self.find_input.clear)
        self.find_input.addAction(self.find_action, QLineEdit.ActionPosition.TrailingPosition)
        self.case_cb = QCheckBox(self.menu_teksten["Hoofdlettergevoelig"])
        self.next_btn = QPushButton(self.menu_teksten["Volgende"])
        self.prev_btn = QPushButton(self.menu_teksten["Vorige"])

        # vervangen
        self.replace_label = QLabel(self.menu_teksten["Vervangen door:"])
        self.completer_vervang = QtWidgets.QCompleter(self.zoek_suggesties)
        self.replace_input = QLineEdit()
        self.replace_input.setCompleter(self.completer_vervang)
        self.replace_input.setStyleSheet(styles.zoekveld_style)
        self.replace_action = QAction(icon_from_text("\U0000232B"), "Wissen", self.replace_input)
        self.replace_action.triggered.connect(self.replace_input.clear)
        self.replace_input.addAction(self.replace_action, QLineEdit.ActionPosition.TrailingPosition)
        self.replace_btn = QPushButton(self.menu_teksten["Vervangen"])
        self.replace_all_btn = QPushButton(self.menu_teksten["Alles vervangen"])

        # layout regelnummer
        self.goto_layout = QHBoxLayout()
        self.goto_layout.addWidget(self.goto_label)
        self.goto_layout.addWidget(self.goto_input)
        self.goto_layout.addWidget(self.goto_button)
        self.goto_layout.addStretch()
        self.goto_layout.addWidget(self.langste_regel_button)


        # Layout
        self.top_layout = QHBoxLayout()
        self.top_layout.addWidget(self.find_label)
        self.top_layout.addWidget(self.find_input)
        self.top_layout.addWidget(self.prev_btn)
        self.top_layout.addWidget(self.next_btn)

        self.bottom_layout = QHBoxLayout()
        self.bottom_layout.addWidget(self.replace_label)
        self.bottom_layout.addWidget(self.replace_input)
        self.bottom_layout.addWidget(self.case_cb)
        self.bottom_layout.addWidget(self.replace_btn)
        self.bottom_layout.addWidget(self.replace_all_btn)

        self.main_layout = QVBoxLayout()
        self.main_layout.addLayout(self.goto_layout)
        self.main_layout.addLayout(self.top_layout)
        self.main_layout.addLayout(self.bottom_layout)

        self.v_layout.addLayout(self.main_layout)

        # Signalen
        self.next_btn.clicked.connect(self.find_next)
        self.prev_btn.clicked.connect(self.find_previous)
        self.replace_btn.clicked.connect(self.replace_one)
        self.replace_all_btn.clicked.connect(self.replace_all)
        self.find_input.textChanged.connect(self.update_highlight)
        self.case_cb.stateChanged.connect(self.update_highlight)

        # Highlight format
        self.highlight_format = QTextCharFormat()
        self.highlight_format.setBackground(QColor("#FFF59D"))  # lichtgeel
        self.match_format = QTextCharFormat()
        self.match_format.setBackground(QColor("#FFCC80"))  # geselecteerde match iets donkerder
        #

        #v_layout.addWidget(self.statusBar(), 0)
        self.statusBar().showMessage(self.meldingen["Ready"], 3000)

        # Editor links
        self.editor = CodeEditor()
        self.editor.set_highlighter(MarkdownHighlighter)
        self.h_layout.addWidget(self.editor, 1)

        self.editor.textChanged.connect(self.on_text_changed)

        # Outline panel
        self.outline_panel = OutlinePanel()
        self.h_layout.addWidget(self.outline_panel, 0)
        self.outline_panel.itemClicked.connect(self.jump_to_heading)  # _panel


        # Preview rechts
        self.preview = QWebEngineView()
        self.h_layout.addWidget(self.preview, 1)

        # layouts
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(10)
        self.layout.addLayout(self.v_layout)

        # Live updates
        self.editor.textChanged.connect(self.update_preview)

        # Initial render
        self.update_preview()

        self.editor.verticalScrollBar().valueChanged.connect(self.sync_scroll_to_preview)

    
    def maak_menu_punt(self, naam_actie, naam_in_menu, sneltoets, functie):
        self.actie[naam_actie] = QAction(naam_in_menu, self)
        if len(sneltoets) > 1:
            self.actie[naam_actie].setShortcut(sneltoets)
        self.actie[naam_actie].triggered.connect(functie)
        return
    

    def load_config(self):
        """
        try:
            with open("config.yaml", "r", encoding='utf-8') as f:
                config = yaml.safe_load(f)
        except FileNotFoundError:
            config = {}
        """
        config = {}
        database = self.settings.value("database", "/home/kees/Data/memo.db", type=str)
        darkmode = self.settings.value("darkmode", "light", type=str)
        opslaglocatie = self.settings.value("opslaglocatie", "/home/kees/Data", type=str)
        opslaglocatie_keuze_teksten = self.settings.value("opslaglocatie_keuze_teksten", "/home/kees/Data/keuze_teksten.yaml", type=str)
        language = self.settings.value("language", "nl", type=str)
        font_path = self.settings.value("font_path", "/home/kees/Data/FreeSerif.ttf", type=str)
        voorgrondkleur = self.settings.value("voorgrondkleur", "#111111", type=str)
        achtergrondkleur = self.settings.value("achtergrondkleur", "#FFFFFF", type=str)
        favoriete_font = self.settings.value("favoriete_font", ["Arial", 12], type=list)

        config["database"] = database
        config["darkmode"] = darkmode
        config["opslaglocatie"] = opslaglocatie
        config["opslaglocatie_keuze_teksten"] = opslaglocatie_keuze_teksten
        config["language"] = language
        config["font_path"] = font_path
        config["voorgrondkleur"] = voorgrondkleur
        config["achtergrondkleur"] = achtergrondkleur
        config["favoriete_font"] = favoriete_font
        #print("Loaded config:", config)
        return config

    def load_config_keuze_teksten(self):
        try:
            with open(self.opslaglocatie_keuze_teksten, "r", encoding='utf-8') as f:
                config_keuze_teksten = yaml.safe_load(f)
        except FileNotFoundError:
            config_keuze_teksten = {}
        return config_keuze_teksten

    def load_css_config(self):
        try:
            with open("css_config.yaml", "r", encoding='utf-8') as f:
                css_config = yaml.safe_load(f)
        except FileNotFoundError:
            css_config = {}
        return css_config

    def set_file_label(self, name):
        f_name = name
        length = len(name)
        if length > 80:
            f_name = name[0:39] + "..." + name[-39:]
        self.file_label.setText(f_name)
        self.file_label.setToolTip(name)

    def set_window_title(self, name):
        w_name = name
        length = len(name)
        if length > 80:
            w_name = name[0:39] + "..." + name[-39:]
        self.setWindowTitle(w_name)

    def on_text_changed(self):
        self.unsaved_changes = True
        self.statusBar().showMessage(self.meldingen["Onopgeslagen wijzigingen"])

    def parse_headings(self):
        text = self.editor.toPlainText().split("\n")
        headings = []

        for i, line in enumerate(text):
            match = re.match(r'^(#{1,6})\s+(.*)', line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                headings.append((level, title, i))

        return headings

    # menu acties

    def nieuw(self):        
        if self.unsaved_changes:
            reply = QMessageBox.question(self, self.meldingen["Waarschuwing"], 
                                         self.meldingen["Huidig bestand is nog niet opgeslagen. Wil je de wijzigingen opslaan?"])
            if reply == QMessageBox.StandardButton.Yes:
                self.opslaan()
        self.editor.clear()
        self.set_window_title(self.meldingen["Geen naam"])
        self.current_path = None 
        self.statusBar().showMessage(self.meldingen["Nieuw Bestand"])
        self.set_file_label("?")

    def openen(self):        
        if self.unsaved_changes:
            reply = QMessageBox.question(self, self.meldingen["Waarschuwing"], 
                                         self.meldingen["Huidig bestand is nog niet opgeslagen. Wil je de wijzigingen opslaan?"])
            if reply == QMessageBox.StandardButton.Yes:
                self.opslaan()
        try:
            fname = QFileDialog.getOpenFileName(self, self.meldingen["Open bestand"], self.mijn_configuratie["opslaglocatie"], 'Alle bestanden (*)')
            self.set_window_title(fname[0])
            self.set_file_label(fname[0])
            
            with open(fname[0], 'r') as f:
                filetext = f.read()
                self.editor.setPlainText(filetext)
            self.current_path = fname[0]
            self.load_highlighter()
            self.statusBar().showMessage(self.meldingen["Bestand geopend"])
        except Exception as e:
            self.dialog_critical(str(e))

    def invoegen(self):
        try:
            fname = QFileDialog.getOpenFileName(self, self.meldingen["Tekst of markdown bestand invoegen"], self.mijn_configuratie["opslaglocatie"], 'Alle bestanden (*)')
            with open(fname[0], 'r') as f:
                filetext = f.read()
                self.editor.insertPlainText(filetext)
            self.statusBar().showMessage(self.meldingen["Bestand ingevoegd"])
        except Exception as e:
            self.dialog_critical(str(e))

    def opslaan(self):        
        if self.current_path is not None:
            filetext = self.editor.toPlainText()
            try:
                with open(self.current_path, 'w') as f:
                    f.write(filetext)
                self.statusBar().showMessage(self.meldingen["Bestand opgeslagen"])
                self.set_file_label(self.current_path)
                self.unsaved_changes = False
            except Exception as e:
                self.dialog_critical(str(e))
        else:
            self.opslaan_als()

    def opslaan_als(self, save_path="_no_name_"):   
        save_my_path = str(save_path)  # Ensure save_path is a string
        try:
            if save_my_path=="False" or save_my_path=="_no_name_":
                pathname = QFileDialog.getSaveFileName(self, self.meldingen["Bestand opslaan"], self.mijn_configuratie["opslaglocatie"], 'Tekst bestanden (*.txt)')
            else:
                pathname = (save_my_path, 'Tekst bestanden (*.txt)')
            filetext = self.editor.toPlainText()
            with open(pathname[0], 'w') as f:
                f.write(filetext)
            self.current_path = pathname[0]
            self.set_window_title(pathname[0])
            self.set_file_label(pathname[0])
            self.statusBar().showMessage(self.meldingen["Bestand opgeslagen"])
            self.unsaved_changes = False
        except Exception as e:
            errortekst = self.meldingen["Bestand niet opgeslagen"] + "\n" + str(e)
            self.dialog_critical(errortekst)

    def selectie_opslaan_als(self):
        selectie = self.editor.textCursor()
        if selectie.hasSelection():
            geselecteerde_tekst = selectie.selectedText()
            try:
                pathname = QFileDialog.getSaveFileName(self, self.meldingen["Selectie opslaan als"], self.mijn_configuratie["opslaglocatie"], 'Tekst bestanden (*.txt)')
                with open(pathname[0], 'w') as f:
                    f.write(geselecteerde_tekst)
                self.statusBar().showMessage(self.meldingen["Selectie opgeslagen"])
            except Exception as e:
                errortekst = self.meldingen["Selectie niet opgeslagen"] + "\n" + str(e)
                self.dialog_critical(errortekst)
        else:
            QMessageBox.about(self, self.meldingen["Geen Selectie"], self.meldingen["Selecteer eerst tekst om op te slaan."])

    def afsluiten(self):
        QMessageBox.information(self, self.meldingen["Afsluiten"], self.meldingen["Programma afsluiten."])
        # Alle vensters sluiten
        for widget in QApplication.topLevelWidgets():
            widget.close()

    def kopieren(self):
        self.editor.copy()

    def knippen(self):
        self.editor.cut()

    def plakken(self):
        self.editor.paste()

    def alles_selecteren(self):
        self.editor.selectAll()

    def ongedaan_maken(self):
        self.editor.undo()

    def opnieuw_doen(self):
        self.editor.redo()

    def naar_begin(self):
        cursor = self.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.editor.setTextCursor(cursor)

    def naar_einde(self):
        cursor = self.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.editor.setTextCursor(cursor)

    def naar_begin_regel(self):
        cursor = self.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        self.editor.setTextCursor(cursor)

    def naar_einde_regel(self):
        cursor = self.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
        self.editor.setTextCursor(cursor)

    def closeEvent(self, event):
        if self.unsaved_changes:
            reply = QMessageBox.question(self, self.meldingen['Waarschuwing'], 
                                         self.meldingen['Huidig bestand is nog niet opgeslagen. Wil je de wijzigingen opslaan?'],
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel)
            if reply == QMessageBox.StandardButton.Yes:
                self.opslaan()
                event.accept()
            elif reply == QMessageBox.StandardButton.No:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()

    def normaliseren(self):
        #cursor = self.editor.textCursor()
        volledige_tekst = self.editor.toPlainText()
        tussenstap = ' '.join(volledige_tekst.split('\n'))
        genormaliseerde_tekst = '.\n'.join(tussenstap.split('.'))
        self.editor.setPlainText(genormaliseerde_tekst)

    def geen_hoofdletters(self):
        selectie = self.editor.textCursor()
        if selectie.hasSelection():
            geselecteerde_tekst = selectie.selectedText()
            kleine_tekst = geselecteerde_tekst.lower()
            selectie.insertText(kleine_tekst)
        else:
            QMessageBox.about(self, self.meldingen["Geen Selectie"], self.meldingen["Selecteer eerst tekst om om te zetten naar kleine letters."])

    def hoofdletters(self):
        selectie = self.editor.textCursor()
        if selectie.hasSelection():
            geselecteerde_tekst = selectie.selectedText()
            grote_tekst = geselecteerde_tekst.upper()
            selectie.insertText(grote_tekst)
        else:
            QMessageBox.about(self, self.meldingen["Geen Selectie"], self.meldingen["Selecteer eerst tekst om om te zetten naar hoofdletters."])

    def schrift(self):
        selectie = self.editor.textCursor()
        if selectie.hasSelection():
            geselecteerde_tekst = selectie.selectedText()
            schrift_tekst = ''
            for char in geselecteerde_tekst:
                if 'A' <= char <= 'Z':
                    schrift_char = chr(ord(char) + 0x1D4D0 - ord('A'))
                elif 'a' <= char <= 'z':
                    schrift_char = chr(ord(char) + 0x1D4EA - ord('a'))
                else:
                    schrift_char = char
                schrift_tekst += schrift_char
            selectie.insertText(schrift_tekst)
        else:
            QMessageBox.about(self, self.meldingen["Geen Selectie"], self.meldingen["Selecteer eerst tekst om om te zetten naar schrift."])


    def datum(self):
        nu = datetime.datetime.now()
        datum_nu = nu.strftime("%Y-%m-%d") + " "
        self.editor.insertPlainText(datum_nu)

    def tijd(self):
        nu = datetime.datetime.now()
        tijd_nu = nu.strftime("%H:%M") + " "
        self.editor.insertPlainText(tijd_nu)


    def hoofdstukken_maken_cijfers(self):
        QMessageBox.about(self, self.meldingen["Hoofdstukken Maken"], 
                                      self.meldingen["Dit voegt een markdown kop 1 toe aan regels waar alleen cijfers op staan of alleen cijfers met een punt erachter."])
                
        md_text = self.editor.toPlainText()
        # regels waar alleen cijfers op staan of alleen cijfers met een punt erachter, moeten een markdown kop 1 krijgen
        lines = md_text.splitlines()
        new_lines = []
        for line in lines:
            stripped_line = line.strip()
            if stripped_line.isdigit() or (stripped_line[:-1].isdigit() and stripped_line.endswith(".")):
                new_lines.append("# " + stripped_line)
            else:
                new_lines.append(line)
        new_md_text = "\n".join(new_lines)
        self.editor.setPlainText(new_md_text)

    def hoofdstukken_maken_streepjes(self):
        QMessageBox.about(self, self.meldingen["Hoofdstukken Maken"], 
                                      self.meldingen["Dit voegt een markdown kop 1 toe aan regels waar alleen streepjes op staan."])
                
        md_text = self.editor.toPlainText()
        # regels waar alleen streepjes op staan, moeten een markdown kop 1 krijgen
        lines = md_text.splitlines()
        new_lines = []
        hoofstuk_nummer = -2  # frontmatter overslaan
        for line in lines:
            stripped_line = line.strip()
            if stripped_line == "-" * len(stripped_line) and len(stripped_line) > 0:
                hoofstuk_nummer += 1
                # eerste 2 overslaan, want dat is frontmatter, 
                # en de rest van de streepjes vervangen door een markdown kop 1 
                # met het hoofdstuknummer
                if hoofstuk_nummer > 0:
                    new_lines.append("# " + str(hoofstuk_nummer) + ". ")
                else:
                    new_lines.append(line)
            else:
                new_lines.append(line)
        new_md_text = "\n".join(new_lines)
        self.editor.setPlainText(new_md_text)

    def hoofdstukken_maken_regels(self):
        QMessageBox.about(self, self.meldingen["Hoofdstukken Maken"], 
                                self.meldingen["Dit voegt een markdown kop 1 toe na 5 lege regels."])
                
        md_text = self.editor.toPlainText()
        lines = md_text.splitlines()
        new_lines = []
        aantal_lege_regels = 0
        hoofdstuk_nummer = 0
        for line in lines:
            stripped_line = line.strip()
            if stripped_line == "":
                aantal_lege_regels += 1
            else:
                aantal_lege_regels = 0

            
            if aantal_lege_regels > 4:
                #print(f"Aantal lege regels: {aantal_lege_regels}")
                hoofdstuk_nummer += 1
                new_lines.append("# " + str(hoofdstuk_nummer) + ".")  # voeg een lege regel toe
                aantal_lege_regels = 0
                #print(f"Hoofdstuk {hoofdstuk_nummer} toegevoegd.")
            else:
                new_lines.append(line)
                
        new_md_text = "\n".join(new_lines)
        self.editor.setPlainText(new_md_text)

    def afbeeldingen_verwijderen(self):
        reply = QMessageBox.question(self, self.meldingen["Bevestiging"], self.meldingen["Weet je zeker dat je alle afbeeldingen wilt verwijderen?"], QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            md_text = self.editor.toPlainText()
            # verwijder alle afbeeldingen in markdown-formaat ![alt](url)
            new_md_text = re.sub(r'!\[.*?\]\(.*?\)', '', md_text)
            self.editor.setPlainText(new_md_text)
            QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["Alle afbeeldingen verwijderd."])

    def afbeeldingen_verwijderen_no_popup(self):
        md_text = self.editor.toPlainText()
        # verwijder alle afbeeldingen in markdown-formaat ![alt](url)
        new_md_text = re.sub(r'!\[.*?\]\(.*?\)', '', md_text)
        self.editor.setPlainText(new_md_text)

    def asterisken_verwijderen(self):
        md_text = self.editor.toPlainText()
        # verwijder alle asterisken
        lines = md_text.splitlines()
        new_lines = []
        for line in lines:
            stripped_line = line.strip()
            if "*" in stripped_line:
                stripped_line = stripped_line.replace("*", "")
            new_lines.append(stripped_line)
        new_md_text = "\n".join(new_lines)
        self.editor.setPlainText(new_md_text)

    # menu acties voor keuzeteksten

    def keuze_1(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 1"])

    def keuze_2(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 2"])

    def keuze_3(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 3"])

    def keuze_4(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 4"])

    def keuze_5(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 5"])

    def keuze_6(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 6"])

    def keuze_7(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 7"])

    def keuze_8(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 8"])

    def keuze_9(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 9"])

    def keuze_10(self):
        self.editor.insertPlainText(self.keuze_teksten_inhoud["Keuze 10"])


    def spellcheck(self):
        QMessageBox.information(self, self.meldingen["Spellcheck"], f"{self.meldingen['Spelling controleren']}\n{self.meldingen['Dit kan lang duren']}\n{self.meldingen['Heb dan geduld.']}\n{self.meldingen['Als het klaar is krijg je daar een melding van.']}")
        if not hasattr(self, "spellchecker"):
            self.spellchecker = SpellChecker()
        text = self.editor.toPlainText()
        matches = self.spellchecker.check(text)
        file = self.file_label.text()
        verslag = f"Spellingcontrole verslag voor {file}:\n\n"
        for match in matches:
            line, column = match.get_line_and_column(text)
            cursor = self.editor.textCursor()
            block = self.editor.document().findBlockByNumber(line - 1)
            if block.isValid():
                pos = block.position() + column - 1
            start = pos
            end = pos + match.error_length
            word = self.get_word_from_line_column(line, column, match.error_length)
            verslag += f"Fout: regel:{line} kolom:{column} {word}\nSuggesties: {match.replacements[:5]}\n"

            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            fmt = cursor.charFormat()
            fmt.setUnderlineColor(Qt.GlobalColor.red)
            fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SpellCheckUnderline)
            cursor.setCharFormat(fmt)
        
        timestamp = self.time_stamp()
        verslaglocatie = self.mijn_configuratie["opslaglocatie"] + f"/spellcheck_report_{timestamp}.txt"
        with open(verslaglocatie, "w") as f:
            f.write(verslag)
        QMessageBox.information(self, self.meldingen["Spellcheck"], f"{self.meldingen['Spellingcontrole voltooid!']} {len(matches)} {self.meldingen['fouten gevonden.']}\n{self.meldingen['Verslag opgeslagen in']} {verslaglocatie}")

    def time_stamp(self):
        return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    def lichte_modus(self):
        self.mijn_configuratie["darkmode"] = 'light'
        self.setStyleSheet('')

    def donkere_modus(self):
        self.mijn_configuratie["darkmode"] = 'dark'
        self.setStyleSheet(styles.dark_mode_style)
        

    def blauwe_modus(self):
        self.mijn_configuratie["darkmode"] = 'blue'
        self.setStyleSheet(styles.blue_mode_style)


    def alle_romeinse_cijfers_vervangen(self):
        QMessageBox.about(self, self.meldingen["Alle Romeinse cijfers vervangen"], 
                              self.meldingen["Dit vervangt alle Romeinse cijfers die alleen op een regel staan, of die aan het einde van een regel staan."])
        genormaliseerde_tekst = ""
        aantal_vervangen = 0
        regellijst = self.editor.toPlainText().split('\n')
        for n, r in enumerate(regellijst):
            woorden = r.split()
            aantal_woorden = len(woorden)
            if aantal_woorden > 0:
                if woorden[aantal_woorden - 1].endswith("."):
                    if self.is_dit_een_romeins_cijfer(woorden[aantal_woorden - 1][:-1]):
                        woorden[aantal_woorden - 1] = self.romeinse_cijfers_omzetten(woorden[aantal_woorden - 1][:-1]) + "."
                        aantal_vervangen += 1
                if self.is_dit_een_romeins_cijfer(woorden[aantal_woorden - 1]):
                    woorden[aantal_woorden - 1] = self.romeinse_cijfers_omzetten(woorden[aantal_woorden - 1]) + "."
                    aantal_vervangen += 1
            if aantal_woorden > 2:
                if woorden[0]=="#" or woorden[0]=="##" or woorden[0]=="###" or woorden[0]=="####" or woorden[0]=="#####":
                    if self.is_dit_een_romeins_cijfer(woorden[2]):
                        woorden[2] = self.romeinse_cijfers_omzetten(woorden[2])
                        aantal_vervangen += 1
                    elif woorden[2].endswith(".") and self.is_dit_een_romeins_cijfer(woorden[2][:-1]):
                        woorden[2] = self.romeinse_cijfers_omzetten(woorden[2][:-1]) + "."
                        aantal_vervangen += 1
            genormaliseerde_regel = ' '.join(woorden)
            if n == len(regellijst) -1:
                genormaliseerde_tekst += genormaliseerde_regel
                # bij de laatste regel hoeft er geen \n te worden toegevoegd
            else:
                genormaliseerde_tekst += genormaliseerde_regel + "\n" 
        self.editor.setPlainText(genormaliseerde_tekst)
        #print("aantal vervangingen van Romeinse cijfers:", aantal_vervangen)
        
    def romeinse_cijfers_vervangen(self):
        # indien er een selectie is, dan alleen de selectie omzetten
        selectie = self.editor.textCursor()
        spatie_begin = False
        spatie_eind = False
        
        if selectie.hasSelection():
            geselecteerde_tekst = selectie.selectedText()
            if geselecteerde_tekst.startswith(" "):
                spatie_begin = True
            if geselecteerde_tekst.endswith(" "):
                spatie_eind = True
            cijfers = self.romeinse_cijfers_omzetten(geselecteerde_tekst.strip())
            if spatie_begin:
                cijfers = " " + cijfers
            if spatie_eind:
                cijfers = cijfers + " "
            selectie.insertText(cijfers)
        else:
            QMessageBox.about(self, self.meldingen["Geen Selectie"], 
                              self.meldingen["Selecteer eerst tekst om om te zetten naar cijfers."])

   

    def romeinse_cijfers_omzetten(self, romein_str):
        rom_num = {
            'I': 1,
            'V': 5,
            'X': 10,
            'L': 50,
            'C': 100,
            'D': 500,
            'M': 1000
        }
        if self.is_dit_een_romeins_cijfer(romein_str):
            reeks = []
            getal = 0
            for letter in romein_str:
                reeks.append(rom_num[letter])
            for i, cijfer in enumerate(reeks):
                if i < len(reeks)-1:
                    if cijfer < reeks[i+1]:
                        cijfer = cijfer * -1
                getal += cijfer
            return str(getal)
        else:
            return romein_str
            

    def is_dit_een_romeins_cijfer(self, romein_str):
        for letter in romein_str:
            if letter not in "IVXLCDM":
                return False
        return True    

    def memo(self):
        self.memo_venster = Memo()
        self.memo_venster.show()

    def memolijst(self):
        self.memo_lijst_venster = MemoLijst()
        self.memo_lijst_venster.show()



    def md_link(self):
        pathname = QFileDialog.getOpenFileName(self, self.meldingen["Bestand openen"], self.mijn_configuratie["opslaglocatie"], self.meldingen["Alle bestanden"])
        if pathname[0]:
            bestandsnaam = pathname[0].split('/')[-1]
            md_code = f"[{bestandsnaam}]({pathname[0]})"
            self.editor.insertPlainText(md_code)

    def paragraafteken_invoegen(self):
        self.editor.insertPlainText("§")

    def md_afbeelding(self):
        pathname = QFileDialog.getOpenFileName(self, self.meldingen["Afbeelding openen"], self.mijn_configuratie["opslaglocatie"], self.meldingen["Afbeeldingen (*.png *.jpg *.jpeg *.bmp *.gif);;Alle bestanden (*)"])
        if pathname[0]:
            bestandsnaam = pathname[0].split('/')[-1]
            md_code = f"![{bestandsnaam}]({pathname[0]})"
            self.editor.insertPlainText(md_code)


    def font(self):
        from PyQt6.QtWidgets import QFontDialog
        font, ok = QFontDialog.getFont()
        if ok:
            self.editor.setFont(font)


    def set_font(self, font_name, font_size):
        font = QFont(font_name, int(font_size))
        self.editor.setFont(font)

    def favoriete_font(self):
        font_name, font_size = self.mijn_configuratie['favoriete_font']
        self.set_font(font_name, font_size)


    def css_actie(self):
        self.config_venster = CssBewerken(self.taal)
        self.config_venster.show()

    def html_actie(self):
        bestandsnaam, _ = QFileDialog.getSaveFileName( 
                       self,            
                       "HTML opslaan",            
                       self.mijn_configuratie["opslaglocatie"],            
                       "HTML-bestanden (*.html *.htm);;Alle bestanden (*.*)"        
                       )
        if not bestandsnaam:            
            return
        # toHtml() werkt met een callback        
        self.preview.page().toHtml(            
            lambda html: self.write_html(bestandsnaam, html)        
            )

    def load_highlighter(self):
        path = ""
        i = self.current_path.rfind(".")  # index van de laatste punt       
        if i != -1:
            path = self.current_path[i:]

        if path == ".py":
            self.editor.set_highlighter(PythonHighlighter)
        elif path == ".md":
            self.editor.set_highlighter(MarkdownHighlighter)
        elif path == ".html" or path == ".htm":
            self.editor.set_highlighter(HtmlHighlighter)
        else:
            self.editor.set_highlighter(MarkdownHighlighter)

    def frontmatter(self):
        # invoegen van standaard frontmatter bovenaan het document
        fm = FRONTMATTER_TEXT
        cursor = self.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        cursor.insertText(fm)
        self.editor.setTextCursor(cursor)


    def frontmatter_epub(self):
        # invoegen van standaard frontmatter voor EPUB bovenaan het document
        fm = FRONTMATTER_TEXT_EPUB
        cursor = self.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        cursor.insertText(fm)
        self.editor.setTextCursor(cursor)

    def frontmatter_popup(self):
        fm = self.get_frontmatter()
        # moet window zijn met velden voor title, author, date, tags, description
        self.frontmatter_venster = FrontmatterWindow(fm)
        self.frontmatter_venster.show()
        if self.frontmatter_venster.exec() == QDialog.DialogCode.Accepted:
            waarde = self.frontmatter_venster.resultaat
            self.update_frontmatter(waarde)
        else:
            print("Venster geannuleerd")


    def split_into_chapters(self, md_text):
        regels = md_text.split("\n")
        parts = []
        hoofdstuk_inhoud = ""
        for regel in regels:
            if regel.startswith("# "):
                parts.append(hoofdstuk_inhoud)
                hoofstuktitel = regel[2:].strip()
                parts.append(hoofstuktitel)
                hoofdstuk_inhoud = ""
            else:
                hoofdstuk_inhoud += regel
                if hoofdstuk_inhoud.strip():
                    hoofdstuk_inhoud += "\n"
        if hoofdstuk_inhoud.strip():
            parts.append(hoofdstuk_inhoud)
        chapters = []
        for i in range(1, len(parts), 2):
            title = parts[i].strip()
            content = parts[i+1].strip() if i+1 < len(parts) else ""
            chapters.append((title, content))
        return chapters
    

    def vind_cover_image(self, md_text):
        # Zoek naar een afbeelding in de frontmatter
        meta = self.extract_metadata(md_text)
        cover_file = meta.get("cover_file", "")
        if cover_file and os.path.isfile(cover_file):
            return cover_file

        # Als er geen cover_file is, zoek dan naar de eerste afbeelding in de markdown
        img_match = re.search(r"!\[.*?\]\((.*?)\)", md_text)
        if img_match:
            img_path = img_match.group(1)
            if os.path.isfile(img_path):
                return img_path

        return None  # Geen cover gevonden


    def markdown_to_plain_text(self, md_text, strip_frontmatter=True):

        if strip_frontmatter:
            md_text = re.sub(r"^---\n.*?\n---\n", "", md_text, flags=re.DOTALL)
        html = markdown(md_text)
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text("\n")

        # Opschonen van meerdere nieuwe regels
        lines = [line.strip() for line in text.splitlines()]

        return "\n".join(lines).strip()
    
    def export_txt(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            self.meldingen["Exporteer als Tekstbestand"],
            self.mijn_configuratie["opslaglocatie"],
            self.meldingen["Tekstbestanden (*.txt)"]
        )

        if not path:
            return
        
        md_text = self.editor.toPlainText()
        plain_text = self.markdown_to_plain_text(md_text)

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(plain_text)
        except Exception as e:
            QMessageBox.critical(self, self.meldingen["Fout"], f"{self.meldingen['Fout bij exporteren']}: {e}")
        else:
            QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["Bestand geëxporteerd als tekstbestand!"])


    def woorden_vervangen(self):
        # dit is hoofdlettergevoelig
        leestekens = "!?;:,.'\""  #  als een woord meer dan 1 leesteken bevat, dan gaat deze niet mee
        from woordvervangingen import VERVANGINGEN
        genormaliseerde_tekst = ""
        regellijst = self.editor.toPlainText().split('\n')
        aantal_vervangen = 0
        for n, r in enumerate(regellijst):
            woorden = r.split()
            for i, woord in enumerate(woorden):
                if woord in VERVANGINGEN:
                    woorden[i] = VERVANGINGEN[woord]
                    aantal_vervangen += 1
                elif woord[-1] in leestekens:
                    if woord[:-1] in VERVANGINGEN:
                        woorden[i] = VERVANGINGEN[woord[:-1]] + woord[-1]
                        aantal_vervangen += 1
            genormaliseerde_regel = ' '.join(woorden)
            if n == len(regellijst) -1:
                genormaliseerde_tekst += genormaliseerde_regel
                # bij de laatste regel hoeft er geen \n te worden toegevoegd
            else:
                genormaliseerde_tekst += genormaliseerde_regel + "\n" 
        self.editor.setPlainText(genormaliseerde_tekst)
        #print("woorden vervangen klaar", aantal_vervangen, "woorden vervangen")  # NL


    def goto_regel(self):
        # haal de inhoud op van self.goto_input
        regel_text = self.goto_input.text()
        if not regel_text.isdigit():
            QMessageBox.warning(self, self.meldingen["Waarschuwing"], self.meldingen["Ongeldig regelnummer."])
            return
        regel = int(regel_text)
        cursor = self.editor.textCursor()
        block = self.editor.document().findBlockByNumber(regel - 1)
        if block.isValid():
            cursor.setPosition(block.position())
            self.editor.setTextCursor(cursor)
            self.editor.setFocus()
        else:
            QMessageBox.warning(self, self.meldingen["Waarschuwing"], self.meldingen["Ongeldig regelnummer."])
        
    def langste_regel(self):
        md_text = self.editor.toPlainText()
        lines = md_text.splitlines()
        if lines:
            longest_line = max(lines, key=len)
            lr = lines.index(longest_line) + 1
            QMessageBox.information(self, self.meldingen["Langste regel"], 
                                    self.meldingen["De langste regel is:"] + " " +str(lr) + "\n" + longest_line[:100] + "..." if len(longest_line) > 100 else longest_line)


    def suggestie_toevoegen(self, suggestie):
        # suggestie toevoegen aan het begin van de lijst van suggesties
        if suggestie not in self.zoek_suggesties:
            self.zoek_suggesties.insert(0, suggestie)
            # laatste item verwijderen uit de lijst van suggesties als
            #  er meer dan 49 suggesties zijn
            if len(self.zoek_suggesties) > 49:
                self.zoek_suggesties.pop()
            self.completer_zoek = QtWidgets.QCompleter(self.zoek_suggesties)
            self.find_input.setCompleter(self.completer_zoek)
            self.completer_vervang = QtWidgets.QCompleter(self.zoek_suggesties)
            self.find_input.setCompleter(self.completer_vervang)


    def write_html(self, bestandsnaam, html):
        try:
            with open(bestandsnaam, "w", encoding="utf-8") as f:
                f.write(html)
        except Exception as e:
            QMessageBox.critical(self, self.meldingen["Fout"], f"{self.meldingen['Fout bij opslaan']}: {e}")
        else:
            QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["HTML-bestand opgeslagen!"])



    # Versleuteling en ontsleuteling van tekst met AES-GCM
    def derive_key_from_password(self, password: str, salt: bytes) -> bytes:
        kdf = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1)
        return kdf.derive(password.encode("utf-8"))

    def encrypt_file(self, input_path: str, output_path: str, password: str) -> None:
        nonce = os.urandom(12)
        salt = os.urandom(16)

        key = self.derive_key_from_password(password, salt)
        aesgcm = AESGCM(key)

        with open(input_path, "rb") as f:
            plaintext = f.read()

        ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data=None)

        magic = b"PW01"
        with open(output_path, "wb") as f:
            f.write(magic)
            f.write(salt)
            f.write(nonce)
            f.write(ciphertext)

        """
        # Verwacht: FILE_PASSWORD=...
        password = os.environ.get("FILE_PASSWORD")
        if not password:
            raise SystemExit("Ontbrekende omgevingsvariabele: FILE_PASSWORD")



        encrypt_file(sys.argv[1], sys.argv[2], password)
        print("Versleuteld:", sys.argv[2])
        """

    def decrypt_file(self, input_path: str, output_path: str, password: str) -> None:
        with open(input_path, "rb") as f:
            data = f.read()

        magic = data[:4]
        if magic != b"PW01":
            raise ValueError("Niet-herkend bestand (magic header klopt niet).")

        salt = data[4:20]
        nonce = data[20:32]
        ciphertext = data[32:]

        key = self.derive_key_from_password(password, salt)
        aesgcm = AESGCM(key)

        plaintext = aesgcm.decrypt(nonce, ciphertext, associated_data=None)

        with open(output_path, "wb") as f:
            f.write(plaintext)

    """
    password = os.environ.get("FILE_PASSWORD")
    if not password:
        raise SystemExit("Ontbrekende omgevingsvariabele: FILE_PASSWORD")

    import sys
    if len(sys.argv) != 3:
        print('Gebruik: python decrypt_file.py <input> <output>')
        raise SystemExit(1)

    decrypt_file(sys.argv[1], sys.argv[2], password)
    print("Ontsleuteld:", sys.argv[2])
    """

    def versleutelen(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.meldingen["Versleutel Bestand"],
            self.mijn_configuratie["opslaglocatie"],
            self.meldingen["Alle bestanden (*)"]
        )

        if not path:
            return

        output_path, _ = QFileDialog.getSaveFileName(
            self,
            self.meldingen["Opslaan als"],
            self.mijn_configuratie["opslaglocatie"]  + os.path.basename(path) + ".enc",
            self.meldingen["Versleutelde bestanden (*.enc)"]
        )

        if not output_path:
            return

        if not output_path.endswith(".enc"):
            output_path += ".enc"

        password, ok = QInputDialog.getText(
            self,
            self.meldingen["Wachtwoord invoeren"],
            self.meldingen["Voer een wachtwoord in voor versleuteling:"],
            QLineEdit.EchoMode.Password
        )

        if ok and password:
            try:
                self.encrypt_file(path, output_path, password)
                QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["Bestand succesvol versleuteld!"])
            except Exception as e:
                QMessageBox.critical(self, self.meldingen["Fout"], f"{self.meldingen['Fout bij versleuteling']}: {e}")


    def ontsleutelen(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.meldingen["Ontsleutel Bestand"],
            self.mijn_configuratie["opslaglocatie"],
            self.meldingen["Versleutelde bestanden (*.enc)"]
        )

        if not path:
            return

        output_path, _ = QFileDialog.getSaveFileName(
            self,
            self.meldingen["Opslaan als"],
            self.mijn_configuratie["opslaglocatie"] + "/ontsleuteld_" + os.path.basename(path).replace(".enc", ""),
            self.meldingen["Alle bestanden (*)"]
        )

        if not output_path:
            return

        password, ok = QInputDialog.getText(
            self,
            self.meldingen["Wachtwoord invoeren"],
            self.meldingen["Voer het wachtwoord in voor ontsleuteling:"],
            QLineEdit.EchoMode.Password
        )

        if ok and password:
            try:
                self.decrypt_file(path, output_path, password)
                QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["Bestand succesvol ontsleuteld!"])
            except Exception as e:
                QMessageBox.critical(self, self.meldingen["Fout"], f"{self.meldingen['Fout bij ontsleuteling']}: {e}")


    def get_word_from_line_column(self, line, column, length):
        cursor = self.editor.textCursor()
        block = self.editor.document().findBlockByNumber(line - 1)
        if block.isValid():
            pos = block.position() + column - 1
            cursor.setPosition(pos)
            cursor.setPosition(pos + length, QTextCursor.MoveMode.KeepAnchor)
            return cursor.selectedText()
        return ""


    def go_to_line_column(self, line, column):
        cursor = self.editor.textCursor()
        block = self.editor.document().findBlockByNumber(line - 1)
        if block.isValid():
            pos = block.position() + column - 1
            cursor.setPosition(pos)
            self.editor.setTextCursor(cursor)
            self.editor.setFocus()


    # zoeken en vervangen

    def find_next(self):
        text = self.find_input.text()    
        if not text:
            return
        self.suggestie_toevoegen(text)  # voeg toe aan suggesties
        doc = self.editor.document()    
        cursor = self.editor.textCursor()    
        start_pos = cursor.selectionEnd() if cursor.hasSelection() else cursor.position()
        it = doc.find(text, start_pos)      
        if it.isNull():            
            it = doc.find(text, 0)    # wrap around to start of document
        else:        
            # regex with case-insensitive option        
            regex = QRegularExpression(text)    
            if not self.case_cb.isChecked():    
                regex.setPatternOptions(QRegularExpression.PatternOption.CaseInsensitiveOption)
            else:
                regex.setPatternOptions(QRegularExpression.PatternOption.NoPatternOption)
            it = doc.find(regex, start_pos)        
            if it.isNull():            
                it = doc.find(regex, 0)  # wrap around to start of document
        if not it.isNull():        
            self.editor.setTextCursor(it)        
            self.update_highlight()
            self.editor.setFocus()
        else:
            QMessageBox.information(self, self.meldingen["Zoeken"], self.meldingen["Geen resultaten gevonden."])


    def find_previous(self):
        # backwards search: iterate matches and pick last before current position
        text = self.find_input.text()
        if not text:
            return
        self.suggestie_toevoegen(text)  # voeg toe aan suggesties
        doc = self.editor.document()

        cur = self.editor.textCursor()
        pos = cur.selectionStart() if cur.hasSelection() else cur.position()

        regex = QRegularExpression(text)
        it = doc.find(regex, 0)
        if not self.case_cb.isChecked():
            regex.setPatternOptions(QRegularExpression.PatternOption.CaseInsensitiveOption)
        else:
            regex.setPatternOptions(QRegularExpression.PatternOption.NoPatternOption)

        last = None
        while not it.isNull() and it.selectionEnd() <= pos:
            last = it
            it = doc.find(regex, it.selectionEnd())
        if last:
            self.editor.setTextCursor(last)
        else:
            # wrap to last match in document
            it = doc.find(regex, 0)
            last = None
            while not it.isNull():
                last = it
                it = doc.find(regex, it.selectionEnd())
            if last:
                self.editor.setTextCursor(last)
        self.update_highlight()
        self.editor.setFocus()

    def replace_one(self):
        cursor = self.editor.textCursor()
        find_text = self.find_input.text()
        if not find_text:
            return
        selected = cursor.selectedText()
        if cursor.hasSelection() and ((self.case_cb.isChecked() and selected == find_text) or (not self.case_cb.isChecked() and selected.lower() == find_text.lower())):
            cursor.insertText(self.replace_input.text())
            self.editor.setTextCursor(cursor)
        self.find_next()

    def replace_all(self):
        find_text = self.find_input.text()
        if not find_text:
            return
        text = self.editor.toPlainText()
        if self.case_cb.isChecked():
            new_text = text.replace(find_text, self.replace_input.text())
        else:
            # case-insensitive replace preserving original case is complex; use simple lower-replace
            import re
            pattern = re.compile(re.escape(find_text), re.IGNORECASE)
            new_text = pattern.sub(self.replace_input.text(), text)
        self.editor.setPlainText(new_text)
        self.update_highlight()

    def update_highlight(self):
        # Clear selections and add new extra selections for all matches.
        build_find_text = ""
        find_text = self.find_input.text()
        for char in find_text:
            if char in "$^|\\.*+?()[]{}":
                # Escape special regex characters
                new_find_text = "\\" + char
            else:
                new_find_text = char
            build_find_text += new_find_text
        find_text = build_find_text
        extra_selections = []

        if find_text:
            doc = self.editor.document()
            flags = 0
            regex = QRegularExpression(find_text)
            if not self.case_cb.isChecked():
                regex.setPatternOptions(QRegularExpression.PatternOption.CaseInsensitiveOption)
            else:
                regex.setPatternOptions(QRegularExpression.PatternOption.NoPatternOption)
            it = doc.find(regex, 0)

            cursors = []
            while not it.isNull():
                cursors.append(it)
                it = doc.find(regex, it.selectionEnd())

            # Create ExtraSelection objects
            for c in cursors:
                sel = QTextCursor(c)
                selection = QTextCursor(sel)
                extra = self._make_extra(selection, self.highlight_format)
                extra_selections.append(extra)

            # If current cursor is on a match, make it highlighted differently 
            cur = self.editor.textCursor()
            for i, c in enumerate(cursors):
                if c.selectionStart() <= cur.position() <= c.selectionEnd():
                    # mark this one with match_format
                    extra_selections[i] = self._make_extra(QTextCursor(c), self.match_format)
                    break

        self.editor.setExtraSelections(extra_selections)

    def _make_extra(self, cursor: QTextCursor, fmt: QTextCharFormat):
        from PyQt6.QtWidgets import QTextEdit
        extra = QTextEdit.ExtraSelection()
        extra.cursor = cursor
        extra.format = fmt
        return extra


    def export_epub_to_tts_texts(self):
        # get author and title from frontmatter
        self.afbeeldingen_verwijderen_no_popup()
        md_text = self.editor.toPlainText()
        fm_pattern = r"^---\n.*?\n---\n"
        fm_match = re.search(fm_pattern, md_text, flags=re.DOTALL)
        if fm_match:
            fm_text = fm_match.group(0)
            fm_lines = fm_text.strip().split("\n")
            frontmatter = {}
            for line in fm_lines[1:-1]:  # skip the first and last lines (---)
                if ":" in line:
                    key, value = line.split(":", 1)
                    frontmatter[key.strip()] = value.strip()
            title = frontmatter.get("title", self.meldingen["Mijn Markdown Boek"])
            author = frontmatter.get("author", self.meldingen["Onbekende Auteur"])
        else:
            title = self.meldingen["Mijn Markdown Boek"]
            author = self.meldingen["Onbekende Auteur"]

        naam = f"{author} - {title}"

        path1 = self.mijn_configuratie["opslaglocatie"] + "/" + naam + "/"
        path2 = path1 + "/" + naam + "_TTS_teksten" + "/"
        if not os.path.exists(path1):
            os.makedirs(path1)
        if not os.path.exists(path2):
            os.makedirs(path2)

        save_path = path1 + naam + ".md"
        self.opslaan_als(save_path=save_path)

        # epub
        # leegmaken van de map "images" in de opslaglocatie, zodat oude afbeeldingen niet blijven staan
        images_dir = os.path.join(path1, "epubfiles/images")
        if os.path.exists(images_dir):
            shutil.rmtree(images_dir)

        epub_path = path1 + naam + " - 1" + ".epub"
        self.export_markdown_to_epub(md_text, epub_path)

        QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["EPUB-boek opgeslagen!"])  

        # txt per hoofdstuk

        self.export_txt_per_chapter(path=path2, naam=naam, tts=True)  # Export the current markdown to text files per chapter

        QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["EPUB succesvol geëxporteerd naar TTS-teksten!"])


    def update_frontmatter(self, waarde):
        md_text = self.editor.toPlainText()
        fm_pattern = r"^---\n.*?\n---\n"
        fm_match = re.search(fm_pattern, md_text, flags=re.DOTALL)
        new_fm_text = "---\n"
        for key, value in waarde.items():
            new_fm_text += f"{key}: {value}\n"
        new_fm_text += "---\n"
        if fm_match:
            fm_text = fm_match.group(0)
            new_md_text = re.sub(fm_pattern, new_fm_text + "\n", md_text, flags=re.DOTALL)
            self.editor.setPlainText(new_md_text)
            QMessageBox.information(self, self.meldingen["Succes"], self.meldingen["Frontmatter bijgewerkt!"])
        else:
            QMessageBox.warning(self, self.meldingen["Waarschuwing"], self.meldingen["Geen frontmatter gevonden om bij te werken."])

    def over(self):        
        QMessageBox.information(self, self.meldingen["Over Edith"], self.meldingen["Markdown editor met preview."])

    def edith_help(self):
        self.help_venster = HelpWindow()
        self.help_venster.show()

    def dialog_critical(self, s):
        dlg = QMessageBox(self)
        dlg.setText(s)
        dlg.setIcon(QMessageBox.Icon.Critical)
        dlg.show()
    
    def jump_to_heading(self, item):
        line = item.data(32)  # Retrieve line number from user data
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.Start)
        cursor.movePosition(cursor.MoveOperation.NextBlock, n=line)
        self.editor.setTextCursor(cursor)
        self.editor.setFocus()

    def keuzeteksten_bewerken(self):
        self.config_venster = TabVenster()
        self.config_venster.resize(1600, 600)
        self.config_venster.show()


    def update_preview(self):
        text = self.editor.toPlainText()
        html = render_markdown(text, color_mode=self.color_mode, stijl=self.preview_stijl)  # Pass the color mode and style to the renderer
        self.ratio = self._editor_scroll_ratio()

        # bepaal directory van het huidige bestand
        base_path = getattr(self, "current_file_path", None)
        if base_path:
            base_url = QUrl((base_path))  # assets map in dezelfde directory)
        else:
            base_url = QUrl("file:///")  # fallback

        self.preview.setHtml(html, baseUrl=base_url)
        # Update the outline panel after updating the preview
        self.outline_panel.update_outline(self.parse_headings())

    # Sroll herstellen zodra de pagina geladen is
    def after_load(self, _):
        """
        Dit berekent de maximale verticale scrollafstand (in pixels) die de gebruiker kan scrollen op de pagina.

        Uitleg kort:
        - document.body.scrollHeight = totale hoogte van de inhoud van de pagina.
        - window.innerHeight = hoogte van het zichtbare venster (viewport).
        - h = document.body.scrollHeight - window.innerHeight = 
        het verschil tussen inhoudshoogte en viewport‑hoogte → de maximale scrollTop-waarde (0 tot h). 
        Als h ≤ 0 is, is er niks om te scrollen.
        """
        
        js = f"""
        (function() {{  
                const dbody = document.body;  
                    if (!dbody) return;  
                    const h = dbody.scrollHeight - window.innerHeight;  
                    window.scrollTo(0, h * {self.ratio});}})();
        """

        self.preview.page().runJavaScript(js)

   
    def sync_scroll_to_preview(self):
        self.ratio = self._editor_scroll_ratio()
        
        js = f"""
        (function() {{  const dbody = document.body;  
                     if (!dbody) return;  
                     const h = dbody.scrollHeight - window.innerHeight;  
                     window.scrollTo(0, h * {self.ratio});}})();
        """
        self.preview.page().runJavaScript(js)
        self.preview.page().loadFinished.connect(lambda _: self.after_load(None))
        self.outline_panel.update_outline(self.parse_headings())

    def _editor_scroll_ratio(self):
        sb = self.editor.verticalScrollBar()
        if sb.maximum() == 0:
            return 0
        return sb.value() / sb.maximum()


    def group_chars_into_lines(self, chars):
        lines = {}
        for ch in chars:
            y = round(ch["top"], 1)
            lines.setdefault(y, []).append(ch)

        # sorteer op Y (boven naar beneden)
        sorted_lines = []
        for y in sorted(lines.keys()):
            line = sorted(lines[y], key=lambda c: c["x0"])
            sorted_lines.append(line)
        return sorted_lines
    
    def detect_heading_level(self, font_size):
        if font_size >= font_sizes["H1"]:
            return 1
        if font_size >= font_sizes["H2"]:
            return 2
        if font_size >= font_sizes["H3"]:
            return 3
        return None
    
    def style_text(self, text, fontname):
        if "Bold" in fontname:
            return f"**{text}**"
        if "Italic" in fontname or "Oblique" in fontname:
            return f"*{text}"
        return text
    
    def convert_lines_to_md(self, lines):
        md = []

        for line in lines:
            # combineer chars
            text = "".join(ch["text"] for ch in line).strip()
            if not text:
                md.append("")
                continue

            # detecteer heading
            avg_size = sum(ch["size"] for ch in line) / len(line)
            level = self.detect_heading_level(avg_size)
            if level:
                md.append("#" * level + " " + text)
                continue

            # detecteer bullet list
            if text.startswith(("•", "-", "◦", "‣")):
                md.append("- " + text.lstrip("•-◦‣ "))
                continue

            # detecteer bold/italic per char
            styled = "".join(self.style_text(ch["text"], ch["fontname"]) for ch in line)
            md.append(styled)

        return md


    def extract_metadata(self, md_text):
        """
        Verwacht YAML frontmatter bovenaan het document.
        """
        fm = re.match(r"---\n(.*?)\n---", md_text, re.DOTALL)
        if not fm:
            return {}

        lines = fm.group(1).splitlines()
        fm_data = {}  # dictionary voor keys en values van frontmatter
        for line in lines:
            if ':' in line:
                key, value = line.split(':', 1)
                fm_data[key.strip()] = value.strip()
            else:
                print(f"Geen dubbele punt gevonden in frontmatter-regel: '{line}'")
        return fm_data or {}

    
    def detect_language(self, text: str) -> str:
        try:
            return detect(text)
        except LangDetectException:
            return "unknown"


    def markdown_to_text_per_chapter(self, md_text, strip_frontmatter=True):
        if strip_frontmatter:
            md_text = re.sub(r"^---\n.*?\n---\n", "", md_text, flags=re.DOTALL)
        md_text = ".\n" + md_text  # prepend a dot to ensure the first chapter is detected
        chapters = self.split_into_chapters(md_text)
        chapter_texts = []
        for chapter in chapters:
            html_0 = markdown(chapter[0])  # chapter[0] is the title of the chapter
            html_1 = markdown(chapter[1])  # chapter[1] is the content of the chapter

            html = html_0 + "\n\n" + html_1

            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text("\n")
            lines = [line.strip() for line in text.splitlines()]
            chapter_texts.append("\n".join(lines).strip())
        return chapter_texts

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Markdown_Editor_Menu()
    window.show()
    sys.exit(app.exec())