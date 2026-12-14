# System Ewidencji Ocen Studentów (Flask MVP)

Proste REST API w Pythonie (Flask) do zarządzania ocenami studentów w pamięci, z autoryzacją HTTP Basic Auth dla edycji ocen oraz logowaniem Google OAuth 2.0 (`flask-oauthlib`) przez HTTPS (`ssl_context="adhoc"`).

## 1. Uruchomienie aplikacji

1. Aktywuj środowisko wirtualne `venv`:
   ```bash
   source venv/bin/activate
   ```
   *(Jeśli chcesz utworzyć środowisko od zera, użyj Pythona 3.9–3.11 ze względu na kompatybilność z `Flask-OAuthlib==0.9.6`:)*
   ```bash
   /usr/bin/python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Uzupełnij zmienne środowiskowe w pliku `.env` (szczegóły w sekcji 2).

3. Uruchom serwer HTTPS na `https://localhost:5000`:
   ```bash
   python app.py
   ```
   Aplikacja korzysta z samopodpisanego certyfikatu generowanego przez Werkzeug (`ssl_context="adhoc"`), dlatego przeglądarka wyświetli ostrzeżenie o certyfikacie — zaakceptuj je lokalnie, aby przetestować `/login` i `/google-profile`.

## 2. Konfiguracja Google Cloud Console (OAuth 2.0)

1. Przejdź do [Google Cloud Console](https://console.cloud.google.com/) i utwórz lub wybierz projekt.
2. W menu **APIs & Services -> OAuth consent screen** skonfiguruj ekran zgody (np. typ *External*, dodaj swój adres e-mail jako *Test user*, a w zakresach dodaj `email` i `profile`).
3. W menu **APIs & Services -> Credentials** kliknij **Create Credentials -> OAuth client ID**:
   - **Application type:** `Web application`
   - **Authorized redirect URIs:** dodaj dokładnie:
     ```
     https://localhost:5000/callback
     ```
4. Skopiuj wygenerowane **Client ID** i **Client Secret** i wklej je do pliku `.env`:
   ```env
   FLASK_SECRET_KEY=twoj-losowy-sekretny-klucz
   GOOGLE_CLIENT_ID=twoj-client-id.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=twoj-client-secret
   ```
5. Po uruchomieniu aplikacji otwórz w przeglądarce `https://localhost:5000/login` — po zalogowaniu zostaniesz przekierowany na `/google-profile`, który zwróci JSON `{"email": "..."}`.

## 3. Uruchomienie testów w Postmanie

1. Otwórz aplikację Postman i kliknij **Import**, a następnie wybierz plik `postman_collection.json`.
2. Ponieważ lokalny serwer używa samopodpisanego certyfikatu HTTPS (`adhoc`), w Postmanie wyłącz weryfikację certyfikatu SSL:
   - **Settings -> General -> SSL certificate verification -> OFF**.
3. Upewnij się, że aplikacja `python app.py` jest uruchomiona.
4. Kliknij nazwę zaimportowanej kolekcji **Student Grades MVP - API Tests** -> **Run** (Collection Runner) i uruchom wszystkie 8 żądań (A–H) w kolejności.

## 4. Dostępne endpointy

| Metoda | Ścieżka | Opis | Autoryzacja |
| --- | --- | --- | --- |
| `GET` | `/students` | Lista wszystkich studentów (`200`) lub `404` gdy pusta | Brak |
| `GET` | `/students/<id>` | Dane studenta (`200`) lub `404` | Brak |
| `POST` | `/students` | Dodaje studenta i zwraca nadane `id` (`201`) | Brak |
| `PUT` | `/students/<id>` | Aktualizuje ocenę (`200`, `401`, `404`) | Basic Auth (`admin` / `flask2025`) |
| `DELETE` | `/students/<id>` | Usuwa studenta (`200` lub `404`) | Brak |
| `GET` | `/login` | Przekierowanie do logowania Google OAuth 2.0 | Brak |
| `GET` | `/callback` | Obsługa callbacku OAuth i zapis tokenu w sesji | OAuth |
| `GET` | `/google-profile` | Zwraca `{"email": "..."}` (`200`) lub `401` | Sesja OAuth |

## Zrzuty ekranu
### Testy automatyczne w Postmanie
![Testy Postman](<screenshots/postman - tests.png>)

### Logowanie Google OAuth 2.0
![Google OAuth](<screenshots/Google OAuth.png>)
