import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from tkinter.ttk import Treeview
from datetime import date, datetime
import re
from database import ReservationDatabase

class ReservationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Restaurant Reserveringssysteem")
        self.root.geometry("1000x700")
        self.db = ReservationDatabase()
        self.create_widgets()
        self.refresh_reservations()
    
    def create_widgets(self):
        ttk.Label(self.root, text="🍽️ Restaurant Reserveringssysteem", font=('Arial', 16, 'bold')).pack(pady=10)
        
        main_container = ttk.Frame(self.root)
        main_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        left_frame = ttk.LabelFrame(main_container, text="Nieuwe Reservering", padding="10")
        left_frame.pack(side='left', fill='both', expand=False, padx=(0, 10))
        self.create_form(left_frame)
        
        right_frame = ttk.LabelFrame(main_container, text="Huidige Reserveringen", padding="10")
        right_frame.pack(side='right', fill='both', expand=True)
        self.create_reservations_view(right_frame)
    
    def create_form(self, parent):
        fields = [
            ("Naam:", "naam_entry"),
            ("Email:", "email_entry"),
            ("Telefoon:", "telefoon_entry"),
            ("Datum (DD-MM-YYYY):", "datum_entry")
        ]
        
        for i, (label_text, entry_name) in enumerate(fields):
            ttk.Label(parent, text=label_text).grid(row=i, column=0, sticky='w', pady=2)
            entry = ttk.Entry(parent, width=25)
            entry.grid(row=i, column=1, pady=2, padx=(5, 0))
            setattr(self, entry_name, entry)
        
        self.datum_entry.insert(0, date.today().strftime('%d-%m-%Y'))
        
        ttk.Label(parent, text="Tijd:").grid(row=4, column=0, sticky='w', pady=2)
        tijden = [f"{uur:02d}:{min}" for uur in range(12, 23) for min in ['00', '30']]
        self.tijd_combo = ttk.Combobox(parent, values=tijden, width=23, state='readonly')
        self.tijd_combo.grid(row=4, column=1, pady=2, padx=(5, 0))
        self.tijd_combo.set('18:00')
        
        ttk.Label(parent, text="Aantal personen:").grid(row=5, column=0, sticky='w', pady=2)
        self.personen_spinbox = ttk.Spinbox(parent, from_=1, to=12, width=23)
        self.personen_spinbox.grid(row=5, column=1, pady=2, padx=(5, 0))
        self.personen_spinbox.set('2')
        
        ttk.Label(parent, text="Opmerkingen:").grid(row=6, column=0, sticky='nw', pady=2)
        self.opmerkingen_text = tk.Text(parent, width=20, height=3)
        self.opmerkingen_text.grid(row=6, column=1, pady=2, padx=(5, 0))
        
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=7, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="Reserveren", command=self.voeg_reservering_toe).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Reset", command=self.reset_form).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Tafels", command=self.toon_tafels).pack(side='left', padx=5)
    
    def create_reservations_view(self, parent):
        filter_frame = ttk.Frame(parent)
        filter_frame.pack(fill='x', pady=(0, 10))
        
        ttk.Label(filter_frame, text="Filter op datum:").pack(side='left')
        self.filter_datum_entry = ttk.Entry(filter_frame, width=12)
        self.filter_datum_entry.pack(side='left', padx=(5, 0))
        self.filter_datum_entry.insert(0, date.today().strftime('%d-%m-%Y'))
        
        ttk.Button(filter_frame, text="Filter", command=self.filter_reservations).pack(side='left', padx=5)
        ttk.Button(filter_frame, text="Alle", command=self.refresh_reservations).pack(side='left', padx=2)
        
        columns = ('ID', 'Naam', 'Email', 'Datum', 'Tijd', 'Personen', 'Tafel', 'Status')
        self.tree = Treeview(parent, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100, minwidth=50)
        
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Button-3>", self.show_context_menu)
        
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="Verwijder", command=self.verwijder_reservering)
        self.context_menu.add_command(label="Details", command=self.toon_details)
    
    def voeg_reservering_toe(self):
        if not self.valideer_form():
            return
        
        naam = self.naam_entry.get().strip()
        email = self.email_entry.get().strip()
        telefoon = self.telefoon_entry.get().strip()
        datum_str = self.datum_entry.get().strip()
        tijd = self.tijd_combo.get()
        aantal_personen = int(self.personen_spinbox.get())
        opmerkingen = self.opmerkingen_text.get('1.0', tk.END).strip()
        
        try:
            datum_obj = datetime.strptime(datum_str, '%d-%m-%Y').date()
            datum = datum_obj.strftime('%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Fout", "Ongeldige datum format. Gebruik DD-MM-YYYY")
            return
        success, message = self.db.voeg_reservering_toe(naam, email, telefoon, datum, tijd, 
                                                       aantal_personen, opmerkingen=opmerkingen)
        
        if success:
            messagebox.showinfo("Succes", message)
            self.reset_form()
            self.refresh_reservations()
        else:
            messagebox.showerror("Fout", message)
    
    def valideer_form(self):
        if not self.naam_entry.get().strip():
            messagebox.showerror("Fout", "Naam is verplicht")
            return False
        
        email = self.email_entry.get().strip()
        if not email or not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email):
            messagebox.showerror("Fout", "Geldig email adres is verplicht")
            return False
        
        datum_str = self.datum_entry.get().strip()
        try:
            datum = datetime.strptime(datum_str, '%d-%m-%Y').date()
            if datum < date.today():
                messagebox.showerror("Fout", "Datum kan niet in het verleden liggen")
                return False
        except ValueError:
            messagebox.showerror("Fout", "Ongeldige datum format. Gebruik DD-MM-YYYY")
            return False
        
        try:
            aantal_personen = int(self.personen_spinbox.get())
            if aantal_personen < 1 or aantal_personen > 12:
                messagebox.showerror("Fout", "Aantal personen moet tussen 1 en 12 zijn")
                return False
        except ValueError:
            messagebox.showerror("Fout", "Aantal personen moet een nummer zijn")
            return False
        
        return True
    
    def reset_form(self):
        self.naam_entry.delete(0, tk.END)
        self.email_entry.delete(0, tk.END)
        self.telefoon_entry.delete(0, tk.END)
        self.datum_entry.delete(0, tk.END)
        self.datum_entry.insert(0, date.today().strftime('%d-%m-%Y'))
        self.tijd_combo.set('18:00')
        self.personen_spinbox.set('2')
        self.opmerkingen_text.delete('1.0', tk.END)
    
    def refresh_reservations(self, filter_datum=None):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        reserveringen = self.db.haal_reserveringen_op(filter_datum)
        
        for reservering in reserveringen:
            datum_obj = datetime.strptime(reservering[4], '%Y-%m-%d').date()
            datum_str = datum_obj.strftime('%d-%m-%Y')
            
            self.tree.insert('', 'end', values=(
                reservering[0], reservering[1], reservering[2], datum_str,
                reservering[5], reservering[6], f"Tafel {reservering[7] or 'TBD'}",
                reservering[9] or 'Bevestigd'
            ))
    
    def filter_reservations(self):
        datum_str = self.filter_datum_entry.get().strip()
        if not datum_str:
            self.refresh_reservations()
            return
        
        try:
            datum_obj = datetime.strptime(datum_str, '%d-%m-%Y').date()
            datum = datum_obj.strftime('%Y-%m-%d')
            self.refresh_reservations(datum)
        except ValueError:
            messagebox.showerror("Fout", "Ongeldige datum format. Gebruik DD-MM-YYYY")
    
    def show_context_menu(self, event):
        item = self.tree.selection()[0] if self.tree.selection() else None
        if item:
            self.context_menu.post(event.x_root, event.y_root)
    
    def verwijder_reservering(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Waarschuwing", "Selecteer eerst een reservering")
            return
        
        item = selection[0]
        values = self.tree.item(item, 'values')
        reservering_id = values[0]
        naam = values[1]
        
        if messagebox.askyesno("Bevestiging", 
                              f"Weet je zeker dat je de reservering van {naam} wilt verwijderen?"):
            if self.db.verwijder_reservering(reservering_id):
                messagebox.showinfo("Succes", "Reservering is verwijderd")
                self.refresh_reservations()
            else:
                messagebox.showerror("Fout", "Kon reservering niet verwijderen")
    
    def toon_details(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Waarschuwing", "Selecteer eerst een reservering")
            return
        
        values = self.tree.item(selection[0], 'values')
        reservering_id = values[0]
        reserveringen = self.db.haal_reserveringen_op()
        reservering = next((r for r in reserveringen if str(r[0]) == str(reservering_id)), None)
        
        if reservering:
            details = f"""ID: {reservering[0]}
Naam: {reservering[1]}
Email: {reservering[2]}
Telefoon: {reservering[3] or 'Niet opgegeven'}
Datum: {datetime.strptime(reservering[4], '%Y-%m-%d').strftime('%d-%m-%Y')}
Tijd: {reservering[5]}
Aantal personen: {reservering[6]}
Tafel: {reservering[7] or 'Nog niet toegewezen'}
Status: {reservering[9] or 'Bevestigd'}
Opmerkingen: {reservering[8] or 'Geen'}"""
            messagebox.showinfo("Details", details)
    
    def toon_tafels(self):
        tafels = self.db.haal_tafels_op()
        
        window = tk.Toplevel(self.root)
        window.title("Tafels Overzicht")
        window.geometry("400x300")
        
        tree = Treeview(window, columns=('Nummer', 'Capaciteit', 'Locatie', 'Beschikbaar'), show='headings')
        
        for col in tree['columns']:
            tree.heading(col, text=col)
            tree.column(col, width=90)
        
        for tafel in tafels:
            tree.insert('', 'end', values=(
                f"Tafel {tafel[0]}", tafel[1], tafel[2], "Ja" if tafel[3] else "Nee"
            ))
        
        tree.pack(fill='both', expand=True, padx=10, pady=10)
        ttk.Button(window, text="Sluiten", command=window.destroy).pack(pady=10)

def main():
    root = tk.Tk()
    app = ReservationApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()