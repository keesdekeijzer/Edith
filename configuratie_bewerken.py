from PyQt6.QtWidgets import QButtonGroup, QDialog, QLabel, QMessageBox, QRadioButton
from PyQt6.QtWidgets import QVBoxLayout, QHBoxLayout, QPushButton as QButton
import yaml

from teksten_config import config_meldingen_de, config_meldingen_en, config_meldingen_nl

#from config import self.configuratie

from PyQt6.QtCore import QSettings, QStandardPaths

label_stylesheet = """
QLabel {        
                background-color: #58db40;        
                color: white;        
                border: none;        
                border-radius: 6px;        
                padding: 8px 16px;    }
"""

button_stylesheet = """
QPushButton {        
                background-color: #3498db;        
                color: white;        
                border: none;        
                border-radius: 6px;        
                padding: 8px 16px;    }
                QPushButton:hover {        
                background-color: #2980b9;    }
                QPushButton:pressed {        
                background-color: #1f618d;    }
"""

class ConfiguratieBewerken(QDialog):
    def __init__(self, taal='nl'):
        super().__init__()
        self.taal = taal
        
        self.setModal(True)
        #self.setup_ui()
        #self.test()

        self.settings = QSettings("Edith", "Edith Markdown Editor")  # Application name and organization
        

        self.configuratie = self.load_config()  # Load configuration from config.yaml

        self.taal = self.configuratie.get("language", "nl")

        self.config_meldingen = {}

        if self.taal == "en":
            self.config_meldingen = config_meldingen_en
        elif self.taal == "de":
            self.config_meldingen = config_meldingen_de
        else:
            self.config_meldingen = config_meldingen_nl

        self.setup_ui()

        self.setWindowTitle(self.config_meldingen["Configuratie bewerken"])

    def setup_ui(self):

        self.main_layout = QVBoxLayout()

        self.layout1 = QVBoxLayout()
        label = QLabel(self.config_meldingen["Hier kun je de configuratie bewerken."])
        self.layout1.addWidget(label)

        self.layout2 = QVBoxLayout()
        label2 = QLabel("Light mode / Dark mode / Blue mode")
        label2.setStyleSheet(label_stylesheet)
        self.layout2.addWidget(label2)

        self.groep_mode = QButtonGroup(self)
        self.mode_choice1 = QRadioButton("Light mode")
        self.mode_choice2 = QRadioButton("Dark mode")
        self.mode_choice3 = QRadioButton("Blue mode")
        self.layout2.addWidget(self.mode_choice1)
        self.layout2.addWidget(self.mode_choice2)
        self.layout2.addWidget(self.mode_choice3)
        self.groep_mode.addButton(self.mode_choice1, 1) 
        self.groep_mode.addButton(self.mode_choice2, 2)
        self.groep_mode.addButton(self.mode_choice3, 3)
        

        self.layout3 = QVBoxLayout()

        label3 = QLabel("Language / Taal / Sprache")
        label3.setStyleSheet(label_stylesheet)
        self.layout3.addWidget(label3)


        self.groep_taal = QButtonGroup(self)
        self.mode_choice4 = QRadioButton("Dutch")
        self.mode_choice5 = QRadioButton("English")
        self.mode_choice6 = QRadioButton("German")
        self.layout3.addWidget(self.mode_choice4)
        self.layout3.addWidget(self.mode_choice5)
        self.layout3.addWidget(self.mode_choice6)
        self.groep_taal.addButton(self.mode_choice4, 1)
        self.groep_taal.addButton(self.mode_choice5, 2)
        self.groep_taal.addButton(self.mode_choice6, 3)
        

        config = self.load_config()

        if config.get('darkmode') == 'light':
            self.mode_choice1.setChecked(True)
        elif config.get('darkmode') == 'dark':
            self.mode_choice2.setChecked(True)
        else:
            self.mode_choice3.setChecked(True)

        if config.get('language') == 'nl':
            self.mode_choice4.setChecked(True)
        elif config.get('language') == 'en':    
            self.mode_choice5.setChecked(True)
        else:
            self.mode_choice6.setChecked(True)

        self.layout4 = QVBoxLayout()

        label4 = QLabel("Save location: ")
        label4.setStyleSheet(label_stylesheet)
        self.layout4.addWidget(label4)

        self.label5 = QLabel(self.configuratie.get("opslaglocatie", "/home/kees/Data/"))
        self.layout4.addWidget(self.label5)

        location_btn = QButton("Change location")
        location_btn.setStyleSheet(button_stylesheet)
        self.layout4.addWidget(location_btn)
        location_btn.clicked.connect(self.change_location)

        self.layout5 = QVBoxLayout()

        mode_btn = QButton("Submit")
        mode_btn.setStyleSheet(button_stylesheet)
        self.layout5.addWidget(mode_btn)  
        mode_btn.clicked.connect(self.bevestig_mode)

        self.main_layout.addLayout(self.layout1) # intro
        self.main_layout.addLayout(self.layout4) # location 
        self.main_layout.addLayout(self.layout2) # mode
        self.main_layout.addLayout(self.layout3) # taal
        self.main_layout.addLayout(self.layout5) # submit

        self.setLayout(self.main_layout)

    """
    def load_config(self):
        try:
            with open("config.yaml", "r", encoding='utf-8') as f:
                config = yaml.safe_load(f)
        except FileNotFoundError:
            config = {}
        return config
    """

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

    
    def save_config(self, config):
        """
        with open("config.yaml", "w", encoding='utf-8') as f:
            yaml.safe_dump(config, f, sort_keys=False)
        """
        self.settings.setValue("database", config.get("database", "/home/kees/Data/memo.db"))
        self.settings.setValue("darkmode", config.get("darkmode", "light"))
        self.settings.setValue("opslaglocatie", config.get("opslaglocatie", "/home/kees/Data"))
        self.settings.setValue("opslaglocatie_keuze_teksten", config.get("opslaglocatie_keuze_teksten", "/home/kees/Data/keuze_teksten.yaml"))
        self.settings.setValue("language", config.get("language", "nl"))
        self.settings.setValue("font_path", config.get("font_path", "/home/kees/Data/FreeSerif.ttf"))
        self.settings.setValue("voorgrondkleur", config.get("voorgrondkleur", "#111111"))
        self.settings.setValue("achtergrondkleur", config.get("achtergrondkleur", "#FFFFFF"))
        self.settings.setValue("favoriete_font", config.get("favoriete_font", ["Arial", 12]))
        

    """
    def test(self):
        config = self.load_config()
        print(config)
        config['darkmode'] = 'light'
        self.save_config(config)
    """

    def bevestig_mode(self):
        print("Mode opgeslagen!")
        config = self.load_config()

        #config["language"] = self.configuratie.get("language", "nl")
        #print("config", config)

        if self.mode_choice1.isChecked():
            config['darkmode'] = 'light'
        elif self.mode_choice2.isChecked():
            config['darkmode'] = 'dark'
        else:
            config['darkmode'] = 'blue'

        if self.mode_choice4.isChecked():
            config['language'] = 'nl'
        elif self.mode_choice5.isChecked(): 
            config['language'] = 'en'
        else:
            config['language'] = 'de'

        self.save_config(config)
        self.melding_opgeslagen()

        
    def melding_opgeslagen(self):
        #print("self.configuratie opgeslagen!")
        QMessageBox.information(self, "Opgeslagen", "Configuratie is opgeslagen!")
        self.close()

    def change_location(self):
        from PyQt6.QtWidgets import QFileDialog
        new_location = QFileDialog.getExistingDirectory(self, "Selecteer nieuwe opslaglocatie")
        if new_location:
            self.configuratie["opslaglocatie"] = new_location
            self.save_config(self.configuratie)
            QMessageBox.information(self, "Opgeslagen", f"Nieuwe opslaglocatie is opgeslagen: {new_location}")
            self.label5.setText(self.configuratie.get("opslaglocatie", "/home/kees/Data/"))