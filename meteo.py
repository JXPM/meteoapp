import io
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import requests
import os
from dotenv import load_dotenv
from plyer import notification
from datetime import datetime
import pytz

load_dotenv()

class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Weather Finder Pro")
        self.root.geometry("800x600")
        
        # Configuration - la clé API est maintenant chargée depuis .env
        self.api_key = os.getenv("OPENWEATHER_API_KEY")
        if not self.api_key:
            messagebox.showerror("Erreur", "Clé API non trouvée dans .env")
            self.root.destroy()
            return
            
        self.base_url = "http://api.openweathermap.org/data/2.5/weather"
        self.forecast_url = "http://api.openweathermap.org/data/2.5/forecast"
        self.icon_url = "https://openweathermap.org/img/wn/{}@2x.png"
        self.notification_enabled = False
        self.refresh_interval = 3600  # 1 heure en secondes
        
        # Variables
        self.city_var = tk.StringVar()
        self.temp_var = tk.StringVar(value="--°C")
        self.feels_like_var = tk.StringVar(value="Ressenti: --°C")
        self.humidity_var = tk.StringVar(value="Humidité: --%")
        self.wind_var = tk.StringVar(value="Vent: -- km/h")
        self.pressure_var = tk.StringVar(value="Pression: -- hPa")
        self.visibility_var = tk.StringVar(value="Visibilité: -- km")
        self.description_var = tk.StringVar(value="Conditions: --")
        self.sunrise_var = tk.StringVar(value="Lever: --:--")
        self.sunset_var = tk.StringVar(value="Coucher: --:--")
        
        # Interface utilisateur
        self.create_widgets()
        
        # Démarrer avec la géolocalisation
        self.get_location_weather()
        
    def create_widgets(self):
        # Frame principale
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Frame de recherche
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(search_frame, text="Ville:").pack(side=tk.LEFT, padx=5)
        self.city_entry = ttk.Entry(search_frame, textvariable=self.city_var, width=30)
        self.city_entry.pack(side=tk.LEFT, padx=5)
        
        search_btn = ttk.Button(search_frame, text="Rechercher", command=self.search_weather)
        search_btn.pack(side=tk.LEFT, padx=5)
        
        location_btn = ttk.Button(search_frame, text="Ma Position", command=self.get_location_weather)
        location_btn.pack(side=tk.LEFT, padx=5)
        
        # Frame d'affichage météo
        weather_frame = ttk.Frame(main_frame)
        weather_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Colonne gauche (icône et température)
        left_col = ttk.Frame(weather_frame)
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.weather_icon = ttk.Label(left_col)
        self.weather_icon.pack(pady=10)
        
        ttk.Label(left_col, textvariable=self.temp_var, font=('Helvetica', 48)).pack(pady=5)
        ttk.Label(left_col, textvariable=self.description_var, font=('Helvetica', 14)).pack(pady=5)
        
        # Colonne droite (détails)
        right_col = ttk.Frame(weather_frame)
        right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20)
        
        details = [
            self.feels_like_var,
            self.humidity_var,
            self.wind_var,
            self.pressure_var,
            self.visibility_var,
            self.sunrise_var,
            self.sunset_var
        ]
        
        for detail in details:
            ttk.Label(right_col, textvariable=detail, font=('Helvetica', 12)).pack(anchor=tk.W, pady=2)
        
        # Prévisions
        forecast_frame = ttk.LabelFrame(main_frame, text="Prévisions sur 5 jours", padding="10")
        forecast_frame.pack(fill=tk.BOTH, pady=10)
        
        self.forecast_days = []
        for i in range(5):
            day_frame = ttk.Frame(forecast_frame)
            day_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
            
            day_label = ttk.Label(day_frame)
            day_icon = ttk.Label(day_frame)
            temp_label = ttk.Label(day_frame)
            
            day_label.pack()
            day_icon.pack()
            temp_label.pack()
            
            self.forecast_days.append({
                'frame': day_frame,
                'day': day_label,
                'icon': day_icon,
                'temp': temp_label
            })
        
        # Contrôles
        controls_frame = ttk.Frame(main_frame)
        controls_frame.pack(fill=tk.X, pady=10)
        
        self.notify_var = tk.BooleanVar()
        notify_check = ttk.Checkbutton(
            controls_frame, 
            text="Activer les notifications", 
            variable=self.notify_var,
            command=self.toggle_notifications
        )
        notify_check.pack(side=tk.LEFT, padx=5)
        
        refresh_btn = ttk.Button(controls_frame, text="Actualiser", command=self.refresh_weather)
        refresh_btn.pack(side=tk.RIGHT, padx=5)
        
    def search_weather(self):
        city = self.city_var.get().strip()
        if not city:
            messagebox.showwarning("Attention", "Veuillez entrer le nom d'une ville")
            return
            
        self.fetch_weather(city=city)
        self.fetch_forecast(city=city)
        
    def get_location_weather(self):
        try:
            import geocoder
            g = geocoder.ip('me')
            if g.latlng:
                lat, lon = g.latlng
                self.fetch_weather(lat=lat, lon=lon)
                self.fetch_forecast(lat=lat, lon=lon)
            else:
                messagebox.showerror("Erreur", "Impossible de déterminer votre position")
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'obtenir la localisation: {str(e)}")
            # Fallback à une ville par défaut
            self.fetch_weather(city="Paris")
            self.fetch_forecast(city="Paris")
    
    def fetch_weather(self, city=None, lat=None, lon=None):
        params = {
            'appid': self.api_key,
            'units': 'metric',
            'lang': 'fr'
        }
        
        if city:
            params['q'] = city
        elif lat and lon:
            params['lat'] = lat
            params['lon'] = lon
        else:
            return
            
        try:
            response = requests.get(self.base_url, params=params)
            data = response.json()
            
            if response.status_code == 200:
                self.update_weather_display(data)
                
                if self.notification_enabled:
                    self.show_notification(data)
            else:
                messagebox.showerror("Erreur", data.get("message", "Erreur inconnue"))
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Erreur", f"Impossible de se connecter au service météo: {str(e)}")
        except Exception as e:
            messagebox.showerror("Erreur", f"Une erreur est survenue: {str(e)}")
    
    def fetch_forecast(self, city=None, lat=None, lon=None):
        params = {
            'appid': self.api_key,
            'units': 'metric',
            'lang': 'fr',
            'cnt': 5
        }
        
        if city:
            params['q'] = city
        elif lat and lon:
            params['lat'] = lat
            params['lon'] = lon
        else:
            return
            
        try:
            response = requests.get(self.forecast_url, params=params)
            data = response.json()
            
            if response.status_code == 200:
                self.update_forecast_display(data)
        except Exception as e:
            print(f"Erreur lors de la récupération des prévisions: {str(e)}")
    
    def update_weather_display(self, data):
        # Mettre à jour les variables principales
        self.city_var.set(f"{data['name']}, {data['sys']['country']}")
        self.temp_var.set(f"{round(data['main']['temp'])}°C")
        self.feels_like_var.set(f"Ressenti: {round(data['main']['feels_like'])}°C")
        self.humidity_var.set(f"Humidité: {data['main']['humidity']}%")
        self.wind_var.set(f"Vent: {round(data['wind']['speed'] * 3.6)} km/h")
        self.pressure_var.set(f"Pression: {data['main']['pressure']} hPa")
        
        visibility = data.get('visibility', 0)
        self.visibility_var.set(f"Visibilité: {visibility / 1000:.1f} km" if visibility else "Visibilité: N/A")
        
        weather_desc = data['weather'][0]['description'].capitalize()
        self.description_var.set(f"Conditions: {weather_desc}")
        
        # Heures de lever/coucher du soleil
        tz = pytz.timezone('Europe/Paris')  # Ajustez selon votre fuseau horaire
        sunrise = datetime.fromtimestamp(data['sys']['sunrise'], tz).strftime('%H:%M')
        sunset = datetime.fromtimestamp(data['sys']['sunset'], tz).strftime('%H:%M')
        self.sunrise_var.set(f"Lever: {sunrise}")
        self.sunset_var.set(f"Coucher: {sunset}")
        
        # Mettre à jour l'icône météo
        icon_code = data['weather'][0]['icon']
        self.update_weather_icon(icon_code)
    
    def update_weather_icon(self, icon_code):
        try:
            response = requests.get(self.icon_url.format(icon_code), stream=True)
            img_data = response.content
            img = Image.open(io.BytesIO(img_data))
            img = img.resize((100, 100), Image.LANCZOS)
            photo = Image.PhotoImage(img)
            self.weather_icon.configure(image=photo)
            self.weather_icon.image = photo
        except Exception as e:
            print(f"Erreur lors du chargement de l'icône: {str(e)}")
    
    def update_forecast_display(self, data):
        # On prend un point par jour (toutes les 24h)
        daily_forecasts = [data['list'][i] for i in range(0, len(data['list']), 8)]
        
        for i, forecast in enumerate(daily_forecasts[:5]):
            day_data = self.forecast_days[i]
            
            # Jour de la semaine
            dt = datetime.fromtimestamp(forecast['dt'])
            day_name = dt.strftime('%a')  # Nom court du jour
            
            # Température
            temp = round(forecast['main']['temp'])
            
            # Icône
            icon_code = forecast['weather'][0]['icon']
            
            # Mise à jour de l'interface
            day_data['day'].configure(text=day_name)
            day_data['temp'].configure(text=f"{temp}°C")
            
            try:
                response = requests.get(self.icon_url.format(icon_code), stream=True)
                img_data = response.content
                img = Image.open(io.BytesIO(img_data))
                img = img.resize((50, 50), Image.LANCZOS)
                photo = Image.PhotoImage(img)
                day_data['icon'].configure(image=photo)
                day_data['icon'].image = photo
            except Exception as e:
                print(f"Erreur lors du chargement de l'icône de prévision: {str(e)}")
    
    def show_notification(self, data):
        city = data['name']
        temp = round(data['main']['temp'])
        desc = data['weather'][0]['description'].capitalize()
        
        notification.notify(
            title=f"Météo à {city}",
            message=f"{temp}°C, {desc}",
            app_name="Weather Finder Pro",
            timeout=10
        )
    
    def toggle_notifications(self):
        self.notification_enabled = self.notify_var.get()
        
        if self.notification_enabled:
            messagebox.showinfo("Notifications", "Notifications activées")
            # Planifier la prochaine notification
            self.schedule_next_notification()
        else:
            messagebox.showinfo("Notifications", "Notifications désactivées")
    
    def schedule_next_notification(self):
        if self.notification_enabled:
            # Rafraîchir les données et montrer une notification
            self.refresh_weather()
            
            # Planifier la prochaine notification
            self.root.after(self.refresh_interval * 1000, self.schedule_next_notification)
    
    def refresh_weather(self):
        if self.city_var.get():
            self.search_weather()
        else:
            self.get_location_weather()

if __name__ == "__main__":
    root = tk.Tk()
    app = WeatherApp(root)
    root.mainloop()