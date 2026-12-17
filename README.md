# 🚗 Σύστημα Διαχείρισης Στόλου - Fleet Management System v2.0

> **Προηγμένο σύστημα διαχείρισης στόλου οχημάτων με σύγχρονη διεπαφή και ολοκληρωμένες λειτουργίες**  
> **Advanced vehicle fleet management system with a modern interface and comprehensive features**

**Γλώσσα / Language:** [Ελληνικά](#-ελληνικά) | [English](#-english)

---

# 🇬🇷 Ελληνικά

## 📋 Περιεχόμενα

- [Επισκόπηση](#-επισκόπηση)
- [Βασικές Λειτουργίες](#-βασικές-λειτουργίες)
- [Νέες Δυνατότητες v2.0](#-νέες-δυνατότητες-v20)
- [Εγκατάσταση](#-εγκατάσταση)
- [Χρήση του Συστήματος](#-χρήση-του-συστήματος)
- [Δομή Αρχείων](#-δομή-αρχείων)
- [Τεχνικές Λεπτομέρειες](#-τεχνικές-λεπτομέρειες)
- [Μελλοντικές Δυνατότητες](#-μελλοντικές-δυνατότητες)
- [Αντιμετώπιση Προβλημάτων](#-αντιμετώπιση-προβλημάτων)
- [Υποστήριξη](#-υποστήριξη)

## 🎯 Επισκόπηση

Το **Fleet Management System v2.0** είναι μια ολοκληρωμένη εφαρμογή διαχείρισης στόλου οχημάτων που προσφέρει:

- **Διαχείριση Οχημάτων** με φωτογραφίες και πλήρη στοιχεία
- **Διαχείριση Οδηγών** με αναλυτικό αρχείο προσωπικών στοιχείων
- **Καταγραφή Κινήσεων** με πλήρη παρακολούθηση διαδρομών
- **Διαχείριση Καυσίμων** με έλεγχο δεξαμενής και αντλίας
- **Διαχείριση Σκοπών** με προσαρμόσιμες κατηγορίες
- **Αναλυτικές Αναφορές** και στατιστικά
- **Σύγχρονη διεπαφή** με responsive design

## 🚀 Βασικές Λειτουργίες

### 1. 🚗 Διαχείριση Κινήσεων Οχημάτων

- Καταγραφή νέων κινήσεων με αυτόματη αρίθμηση
- Παρακολούθηση διαδρομών και χιλιομέτρων
- Επιλογή οδηγού και οχήματος με αναζήτηση
- Καθορισμός σκοπού κίνησης
- Ιστορικό και στατιστικά κινήσεων

### 2. 🚙 Διαχείριση Οχημάτων

- Καταχώρηση οχημάτων με πλήρη στοιχεία
- Φωτογραφίες οχημάτων με drag & drop
- Κατηγοριοποίηση ανά τύπο και σκοπό
- Αναζήτηση και φιλτράρισμα
- Στατιστικά χρήσης ανά όχημα

### 3. 👤 Διαχείριση Οδηγών

- Αρχείο οδηγών με προσωπικά στοιχεία
- Παρακολούθηση δραστηριότητας οδηγών
- Στατιστικά κινήσεων ανά οδηγό
- Σημειώσεις και παρατηρήσεις

### 4. ⛽ Διαχείριση Καυσίμων

- Καταγραφή ανεφοδιασμού καυσίμων
- Παρακολούθηση κατανάλωσης ανά όχημα
- Διαχείριση δεξαμενής (χωρητικότητα 10,000L)
- Παρακολούθηση αντλίας με μετρητή
- Υπολογισμός κόστους και στατιστικά

### 5. 🎯 Διαχείριση Σκοπών

- Προσαρμόσιμοι σκοποί κινήσεων
- Κατηγοριοποίηση σκοπών
- Δυναμική προσθήκη νέων σκοπών
- Ενεργοποίηση/απενεργοποίηση σκοπών

### 6. 📊 Αναφορές & Στατιστικά

- Λεπτομερείς αναφορές ανά περίοδο
- Στατιστικά κατανάλωσης καυσίμων
- Αναλύσεις χρήσης οχημάτων
- Εξαγωγή σε CSV format

## ✨ Νέες Δυνατότητες v2.0

### 🔧 Διεπαφή & Εμπειρία Χρήστη

- **Responsive Layout**: Αυτόματη προσαρμογή σε όλα τα μεγέθη οθόνης
- **Two-Column Design**: Βέλτιστη αξιοποίηση χώρου σε όλες τις καρτέλες
- **Smart Window Management**: Πλήρης οθόνη, maximize, resize με drag
- **Modern UI Components**: Σύγχρονα buttons, frames με hover effects
- **Live Search**: Άμεση αναζήτηση με autocomplete
- **Status Bar**: Πληροφορίες κατάστασης σε πραγματικό χρόνο

### 🛠️ Τεχνικές Βελτιώσεις

- **Modular Architecture**: Διαχωρισμός σε modules (`database.py`, `ui_components.py`, `utils.py`)
- **Enhanced Database**: Νέοι πίνακες, indexes, optimized queries
- **Pump Management**: Ολοκληρωμένη διαχείριση αντλίας καυσίμων
- **Purpose Management**: Δυναμική διαχείριση σκοπών κινήσεων
- **Error Handling**: Βελτιωμένος χειρισμός σφαλμάτων και logging
- **Validation**: Comprehensive validation για όλα τα πεδία

### ⌨️ Συντομεύσεις Πληκτρολογίου

- **F5**: Ανανέωση δεδομένων
- **Ctrl+S**: Backup βάσης δεδομένων
- **Ctrl+Q**: Έξοδος
- **F11**: Πλήρης οθόνη (fullscreen)
- **Alt+Enter**: Toggle maximize
- **Ctrl+0**: Επαναφορά μεγέθους παραθύρου

### 📱 Υποστήριξη Πολλαπλών Οθονών

- Σωστή συμπεριφορά σε πολλαπλές οθόνες
- Αυτόματη προσαρμογή σε διαφορετικές αναλύσεις
- Window management για όλα τα περιβάλλοντα

## 🔧 Εγκατάσταση

### Απαιτήσεις Συστήματος

- **Python 3.7+**
- **Windows 10/11** (προτείνεται)
- **4GB RAM** (ελάχιστο)
- **500MB** ελεύθερος χώρος δίσκου

### Βασική Εγκατάσταση

```bash
# Κλωνοποίηση ή λήψη του project
git clone [repository-url]
cd fleet-management-system

# Εκτέλεση εφαρμογής (χρησιμοποιεί built-in βιβλιοθήκες)
python fleet_manager_improved.py
```

### Πλήρης Εγκατάσταση (προτείνεται)

```bash
# Εγκατάσταση προαιρετικών βιβλιοθηκών για επιπλέον λειτουργίες
pip install -r requirements.txt

# Εκτέλεση εφαρμογής
python fleet_manager_improved.py
```

### Προαιρετικές Βιβλιοθήκες

- **Pillow**: Διαχείριση φωτογραφιών οχημάτων
- **openpyxl**: Εξαγωγή σε Excel format
- **pandas**: Προχωρημένη ανάλυση δεδομένων
- **python-dateutil**: Βελτιωμένος χειρισμός ημερομηνιών

## 📘 Χρήση του Συστήματος

### Πρώτη Εκκίνηση

1. **Εκτελέστε** την εφαρμογή: `python fleet_manager_improved.py`
2. **Εισάγετε** τον κωδικό πρόσβασης (προεπιλογή: `admin123`)
3. **Εξερευνήστε** τις καρτέλες για να γνωρίσετε το σύστημα

### Βασική Ροή Εργασίας

1. **Καταχωρήστε Οδηγούς**: Καρτέλα "Διαχείριση Οδηγών"
2. **Καταχωρήστε Οχήματα**: Καρτέλα "Διαχείριση Οχημάτων"
3. **Προσθέστε Σκοπούς**: Καρτέλα "Διαχείριση Σκοπών" (προαιρετικό)
4. **Καταγράψτε Κινήσεις**: Καρτέλα "Κινήσεις Οχημάτων"
5. **Καταγράψτε Καύσιμα**: Καρτέλα "Διαχείριση Καυσίμων"
6. **Δείτε Αναφορές**: Καρτέλα "Αναφορές & Στατιστικά"

### Συμβουλές Χρήσης

- **Χρησιμοποιήστε** τη λειτουργία αναζήτησης για γρήγορη εύρεση
- **Διπλό κλικ** σε στοιχεία λίστας για επεξεργασία
- **Κάντε backup** τακτικά με Ctrl+S
- **Χρησιμοποιήστε** τα keyboard shortcuts για ταχύτερη εργασία

## 📁 Δομή Αρχείων

```text
fleet-management-system/
├── fleet_manager_improved.py    # Κύρια εφαρμογή
├── config.py                    # Ρυθμίσεις συστήματος
├── database.py                  # Διαχείριση βάσης δεδομένων
├── ui_components.py             # Custom UI components
├── utils.py                     # Βοηθητικές συναρτήσεις
├── requirements.txt             # Απαιτούμενες βιβλιοθήκες
├── README.md                    # Αυτό το αρχείο
├── fleet.db                     # Βάση δεδομένων SQLite
├── fleet_manager.log            # Αρχείο log
├── images/                      # Φωτογραφίες οχημάτων
├── Κινήσεις/                    # Εκτυπωμένες κινήσεις (μελλοντικά)
└── __pycache__/                 # Python cache files
```

## 🔧 Τεχνικές Λεπτομέρειες

### Βάση Δεδομένων

- **SQLite** database με optimized schema
- **Foreign keys** για data integrity
- **Indexes** για βελτιωμένη απόδοση
- **Automatic migrations** για schema updates

### Πίνακες Βάσης

- `vehicles`: Στοιχεία οχημάτων
- `drivers`: Στοιχεία οδηγών
- `movements`: Καταγραφή κινήσεων
- `fuel`: Καταγραφή καυσίμων
- `tank`: Κατάσταση δεξαμενής
- `pump`: Μετρήσεις αντλίας
- `purposes`: Σκοποί κινήσεων
- `system_settings`: Ρυθμίσεις συστήματος

### Αρχιτεκτονική

- **MVC Pattern**: Διαχωρισμός logic, UI, data
- **Event-driven**: Async event handling
- **Modular Design**: Επεκτάσιμη αρχιτεκτονική
- **Error Recovery**: Robust error handling

### Ασφάλεια

- **Input validation** σε όλα τα πεδία
- **SQL injection protection**
- **Backup functionality** με compression
- **Audit logging** για όλες τις ενέργειες

## 🎯 Μελλοντικές Δυνατότητες

### 📋 Σχεδιασμένες Βελτιώσεις

- **PDF Reports**: Εκτύπωση αναφορών σε PDF
- **Movement Tickets**: Εκτύπωση εισιτηρίων κίνησης με logo
- **Advanced Analytics**: Προχωρημένα στατιστικά και γραφήματα
- **Multi-user Support**: Υποστήριξη πολλών χρηστών
- **Cloud Sync**: Συγχρονισμός με cloud storage
- **Mobile App**: Εφαρμογή για κινητά

### 🎫 Εκτύπωση Κινήσεων (Επόμενη Φάση)

Το επόμενο βήμα θα είναι η δημιουργία συστήματος εκτύπωσης εισιτηρίων κίνησης:

- **Template-based**: Προσαρμόσιμα templates με logo εταιρίας
- **PDF Generation**: Αυτόματη δημιουργία PDF αρχείων
- **Dynamic Content**: Αυτόματη συμπλήρωση στοιχείων (όνομα, προορισμός, ώρα)
- **Print Management**: Διαχείριση εκτυπώσεων και αρχειοθέτηση

## 🐛 Αντιμετώπιση Προβλημάτων

### Συχνά Προβλήματα

1. **Πρόβλημα εκκίνησης**: Ελέγξτε αν υπάρχει το Python 3.7+
2. **Database errors**: Ελέγξτε δικαιώματα στον φάκελο
3. **UI issues**: Δοκιμάστε διαφορετικό DPI scaling
4. **Performance**: Κλείστε άλλες εφαρμογές για περισσότερη μνήμη

### Logging & Debugging

- **Log αρχείο**: `fleet_manager.log`
- **Debug mode**: Ενεργοποιήστε verbose logging
- **Error reporting**: Αποθήκευση stack traces

### Backup & Recovery

- **Automatic backup**: Κάθε εβδομάδα
- **Manual backup**: Ctrl+S ή μέσω μενού
- **Database recovery**: Επαναφορά από backup αρχείο

## 📞 Υποστήριξη

### Πληροφορίες Συστήματος

- **Έκδοση**: v2.0
- **Python Version**: 3.7+
- **Database**: SQLite 3
- **UI Framework**: Tkinter

### Χρήσιμα Links

- 📋 [Bug Reports]: Ελέγξτε τα logs πριν αναφέρετε προβλήματα
- 💡 [Feature Requests]: Προτάσεις για νέες λειτουργίες
- 📖 [Documentation]: Πρόσθετη τεκμηρίωση

---

# 🇬🇧 English

## 📋 Table of Contents

- [Overview](#-overview)
- [Core Features](#-core-features)
- [New Features v2.0](#-new-features-v20)
- [Installation](#-installation)
- [Using the System](#-using-the-system)
- [File Structure](#-file-structure)
- [Technical Details](#-technical-details)
- [Future Enhancements](#-future-enhancements)
- [Troubleshooting](#-troubleshooting)
- [Support](#-support)

## 🎯 Overview

The **Fleet Management System v2.0** is a comprehensive vehicle fleet management application offering:

- **Vehicle Management** with photos and complete vehicle details
- **Driver Management** with detailed driver records
- **Movement Tracking** with comprehensive route tracking
- **Fuel Management** with tank and pump monitoring
- **Purpose Management** with customizable categories
- **Detailed Reports** and statistics
- **Modern interface** with responsive design

## 🚀 Core Features

### 1. 🚗 Vehicle Movement Management

- Record new vehicle movements with automatic numbering
- Track routes and mileage
- Searchable driver and vehicle selection
- Specify the purpose of each movement
- Movement history and statistics

### 2. 🚙 Vehicle Management

- Register vehicles with complete details
- Vehicle photos with drag and drop
- Categorization by type and purpose
- Search and filtering
- Usage statistics for each vehicle

### 3. 👤 Driver Management

- Driver records with personal details
- Track driver activity
- Movement statistics by driver
- Notes and remarks

### 4. ⛽ Fuel Management

- Record fuel refueling
- Monitor fuel consumption per vehicle
- Manage the fuel tank (10,000 L capacity)
- Monitor the fuel pump using a meter
- Cost calculations and statistics

### 5. 🎯 Purpose Management

- Customizable movement purposes
- Purpose categorization
- Dynamically add new purposes
- Enable or disable purposes

### 6. 📊 Reports & Statistics

- Detailed reports by period
- Fuel consumption statistics
- Vehicle usage analysis
- Export to CSV format

## ✨ New Features v2.0

### 🔧 Interface & User Experience

- **Responsive Layout**: Automatically adapts to different screen sizes
- **Two-Column Design**: Makes optimal use of space across all tabs
- **Smart Window Management**: Full screen, maximize, and drag-to-resize
- **Modern UI Components**: Modern buttons and frames with hover effects
- **Live Search**: Instant search with autocomplete
- **Status Bar**: Real-time status information

### 🛠️ Technical Improvements

- **Modular Architecture**: Separation into modules (`database.py`, `ui_components.py`, `utils.py`)
- **Enhanced Database**: New tables, indexes, and optimized queries
- **Pump Management**: Comprehensive fuel pump management
- **Purpose Management**: Dynamic management of movement purposes
- **Error Handling**: Improved error handling and logging
- **Validation**: Comprehensive validation for all fields

### ⌨️ Keyboard Shortcuts

- **F5**: Refresh data
- **Ctrl+S**: Back up the database
- **Ctrl+Q**: Exit
- **F11**: Full-screen mode
- **Alt+Enter**: Toggle maximize
- **Ctrl+0**: Restore window size

### 📱 Multi-Monitor Support

- Correct behavior across multiple monitors
- Automatic adaptation to different resolutions
- Window management across display environments

## 🔧 Installation

### System Requirements

- **Python 3.7+**
- **Windows 10/11** (recommended)
- **4 GB RAM** (minimum)
- **500 MB** of free disk space

### Basic Installation

```bash
# Clone or download the project
git clone [repository-url]
cd fleet-management-system

# Run the application (uses built-in libraries)
python fleet_manager_improved.py
```

### Full Installation (Recommended)

```bash
# Install optional libraries for additional features
pip install -r requirements.txt

# Run the application
python fleet_manager_improved.py
```

### Optional Libraries

- **Pillow**: Vehicle photo handling
- **openpyxl**: Export to Excel format
- **pandas**: Advanced data analysis
- **python-dateutil**: Enhanced date handling

## 📘 Using the System

### First Launch

1. **Run** the application: `python fleet_manager_improved.py`
2. **Enter** the password (default: `admin123`)
3. **Explore** the tabs to become familiar with the system

### Basic Workflow

1. **Register Drivers**: Open the "Driver Management" tab
2. **Register Vehicles**: Open the "Vehicle Management" tab
3. **Add Purposes**: Open the "Purpose Management" tab (optional)
4. **Record Movements**: Open the "Vehicle Movements" tab
5. **Record Fuel**: Open the "Fuel Management" tab
6. **View Reports**: Open the "Reports & Statistics" tab

### Usage Tips

- **Use** the search feature to find records quickly
- **Double-click** list items to edit them
- **Back up** regularly using Ctrl+S
- **Use** keyboard shortcuts for faster operation

## 📁 File Structure

```text
fleet-management-system/
├── fleet_manager_improved.py    # Main application
├── config.py                    # System settings
├── database.py                  # Database management
├── ui_components.py             # Custom UI components
├── utils.py                     # Utility functions
├── requirements.txt             # Required libraries
├── README.md                    # This file
├── fleet.db                     # SQLite database
├── fleet_manager.log            # Log file
├── images/                      # Vehicle photos
├── Κινήσεις/                    # Printed movement forms (planned)
└── __pycache__/                 # Python cache files
```

## 🔧 Technical Details

### Database

- **SQLite** database with an optimized schema
- **Foreign keys** for data integrity
- **Indexes** for improved performance
- **Automatic migrations** for schema updates

### Database Tables

- `vehicles`: Vehicle details
- `drivers`: Driver details
- `movements`: Movement records
- `fuel`: Fuel records
- `tank`: Fuel tank status
- `pump`: Pump readings
- `purposes`: Movement purposes
- `system_settings`: System settings

### Architecture

- **MVC Pattern**: Separation of logic, UI, and data
- **Event-driven**: Asynchronous event handling
- **Modular Design**: Extensible architecture
- **Error Recovery**: Robust error handling

### Security

- **Input validation** for all fields
- **SQL injection protection**
- **Backup functionality** with compression
- **Audit logging** for all actions

## 🎯 Future Enhancements

### 📋 Planned Improvements

- **PDF Reports**: Export and print reports as PDF files
- **Movement Tickets**: Print movement tickets with a logo
- **Advanced Analytics**: Advanced statistics and charts
- **Multi-user Support**: Support for multiple users
- **Cloud Sync**: Synchronization with cloud storage
- **Mobile App**: Mobile application

### 🎫 Movement Form Printing (Next Phase)

The next step will be to create a movement-ticket printing system:

- **Template-based**: Customizable templates with a company logo
- **PDF Generation**: Automatic PDF file creation
- **Dynamic Content**: Automatic population of details (name, destination, time)
- **Print Management**: Print management and archiving

## 🐛 Troubleshooting

### Common Issues

1. **Startup problem**: Check that Python 3.7+ is installed
2. **Database errors**: Check folder permissions
3. **UI issues**: Try a different DPI scaling setting
4. **Performance**: Close other applications to free up memory

### Logging & Debugging

- **Log file**: `fleet_manager.log`
- **Debug mode**: Enable verbose logging
- **Error reporting**: Save stack traces

### Backup & Recovery

- **Automatic backup**: Weekly
- **Manual backup**: Ctrl+S or through the menu
- **Database recovery**: Restore from a backup file

## 📞 Support

### System Information

- **Version**: v2.0
- **Python Version**: 3.7+
- **Database**: SQLite 3
- **UI Framework**: Tkinter

### Useful Links

- 📋 [Bug Reports]: Check the logs before reporting issues
- 💡 [Feature Requests]: Suggestions for new features
- 📖 [Documentation]: Additional documentation

---

**🚀 Fleet Management System v2.0**  
**Επαγγελματικό σύστημα διαχείρισης στόλου με σύγχρονη αρχιτεκτονική και φιλική διεπαφή.**  
**Professional fleet management system with a modern architecture and user-friendly interface.**

*Αναπτύχθηκε με έμφαση στη χρηστικότητα, την αξιοπιστία και την επεκτασιμότητα.*  
*Developed with a focus on usability, reliability, and extensibility.*
