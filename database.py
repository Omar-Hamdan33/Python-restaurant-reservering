import sqlite3
import os
from datetime import datetime, date

class ReservationDatabase:
    def __init__(self, db_name="reservations.db"):
        self.db_name = db_name
        self.connection = None
        self.create_database()
    
    def create_database(self):
        try:
            self.connection = sqlite3.connect(self.db_name)
            cursor = self.connection.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reservations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    naam TEXT NOT NULL,
                    email TEXT NOT NULL,
                    telefoon TEXT,
                    datum DATE NOT NULL,
                    tijd TEXT NOT NULL,
                    aantal_personen INTEGER NOT NULL,
                    tafel_nummer INTEGER,
                    opmerkingen TEXT,
                    status TEXT DEFAULT 'Bevestigd',
                    aangemaakt_op TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tafels (
                    nummer INTEGER PRIMARY KEY,
                    capaciteit INTEGER NOT NULL,
                    locatie TEXT,
                    beschikbaar BOOLEAN DEFAULT 1
                )
            ''')
            
            cursor.execute('SELECT COUNT(*) FROM tafels')
            if cursor.fetchone()[0] == 0:
                standaard_tafels = [
                    (1, 2, 'Venster'),
                    (2, 4, 'Centrum'),
                    (3, 6, 'Terras'),
                    (4, 2, 'Venster'),
                    (5, 4, 'Centrum'),
                    (6, 8, 'Privé ruimte'),
                    (7, 2, 'Bar'),
                    (8, 4, 'Centrum')
                ]
                cursor.executemany('INSERT INTO tafels (nummer, capaciteit, locatie) VALUES (?, ?, ?)', standaard_tafels)
            
            self.connection.commit()
            print("Database succesvol aangemaakt/geopend")
            
        except sqlite3.Error as e:
            print(f"Database fout: {e}")
    
    def voeg_reservering_toe(self, naam, email, telefoon, datum, tijd, aantal_personen, tafel_nummer=None, opmerkingen=""):
        try:
            cursor = self.connection.cursor()
            
            if tafel_nummer is None:
                tafel_nummer = self.zoek_beschikbare_tafel(datum, tijd, aantal_personen)
                if tafel_nummer is None:
                    return False, "Geen geschikte tafel beschikbaar voor dit tijdstip"
            
            cursor.execute('''
                INSERT INTO reservations 
                (naam, email, telefoon, datum, tijd, aantal_personen, tafel_nummer, opmerkingen)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (naam, email, telefoon, datum, tijd, aantal_personen, tafel_nummer, opmerkingen))
            
            self.connection.commit()
            return True, f"Reservering succesvol toegevoegd voor tafel {tafel_nummer}"
            
        except sqlite3.Error as e:
            return False, f"Fout bij toevoegen reservering: {e}"
    
    def haal_reserveringen_op(self, datum=None):
        try:
            cursor = self.connection.cursor()
            if datum:
                cursor.execute('SELECT * FROM reservations WHERE datum = ? ORDER BY tijd', (datum,))
            else:
                cursor.execute('SELECT * FROM reservations ORDER BY datum, tijd')
            return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Fout bij ophalen reserveringen: {e}")
            return []
    
    def zoek_beschikbare_tafel(self, datum, tijd, aantal_personen):
        try:
            cursor = self.connection.cursor()
            
            cursor.execute('SELECT nummer FROM tafels WHERE capaciteit >= ? AND beschikbaar = 1', (aantal_personen,))
            geschikte_tafels = cursor.fetchall()
            
            for tafel in geschikte_tafels:
                tafel_nummer = tafel[0]
                cursor.execute('''
                    SELECT COUNT(*) FROM reservations 
                    WHERE tafel_nummer = ? AND datum = ? AND tijd = ?
                ''', (tafel_nummer, datum, tijd))
                
                if cursor.fetchone()[0] == 0:
                    return tafel_nummer
            
            return None
            
        except sqlite3.Error as e:
            print(f"Fout bij zoeken beschikbare tafel: {e}")
            return None
    
    def verwijder_reservering(self, reservering_id):
        try:
            cursor = self.connection.cursor()
            cursor.execute('DELETE FROM reservations WHERE id = ?', (reservering_id,))
            self.connection.commit()
            return True
        except sqlite3.Error as e:
            print(f"Fout bij verwijderen reservering: {e}")
            return False
    
    def haal_tafels_op(self):
        try:
            cursor = self.connection.cursor()
            cursor.execute('SELECT * FROM tafels ORDER BY nummer')
            return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Fout bij ophalen tafels: {e}")
            return []
    
    def close(self):
        if self.connection:
            self.connection.close()