import requests
from bs4 import BeautifulSoup as bs
import csv
from urllib.parse import urljoin
import sys
from pathlib import Path

# L'url de base du site books to scrape
BASE_URL = "https://books.toscrape.com/"
ROOT_DIR = Path(__file__).resolve().parent.parent #racine du projet
OUT_DIR = ROOT_DIR / "output"
CSV_DIR = OUT_DIR / "csv"
IMG_DIR = OUT_DIR / "images"

# crée les dossiers s'ils n'existent pas
CSV_DIR.mkdir(parents=True, exist_ok=True)
IMG_DIR.mkdir(parents=True, exist_ok=True)

#Fonction d'extraction des données d'un seul livre
def extract(book_url):
    response = requests.get(book_url)
    soup = bs(response.text, "html.parser")

    #On definis les variables modifiables qu'on utiliseras dans la fonction
    product_page_url = book_url
    universal_product_code = ""
    price_excluding_tax = ""
    review_rating = 0

    # UPC + prix HT
    product_table = soup.find("table", class_="table table-striped")
    for tr in product_table.find_all("tr"):
        th = tr.find("th").get_text(strip=True)
        td = tr.find("td").get_text(strip=True)
        if th == "UPC":
            universal_product_code = td
        elif th == "Price (excl. tax)":
            price_excluding_tax = td

    # titre
    title = soup.find("h1").get_text(strip=True)

    # prix TTC
    price_including_tax = soup.find("p", class_="price_color").get_text(strip=True)

    # dispo
    availability = soup.find("p", class_="instock availability").get_text(strip=True)

    # description
    desc_tag = soup.find(id="product_description")
    description = desc_tag.find_next("p").get_text(strip=True) if desc_tag else ""

    # catégorie
    ul = soup.find("ul", class_="breadcrumb")
    li_list = ul.find_all("li")
    category = li_list[2].get_text(strip=True)

    # review_rating
    star_rating = soup.find("p", class_="star-rating")
    star_list = star_rating["class"]
    if "One" in star_list:
        review_rating = 1
    elif "Two" in star_list:
        review_rating = 2
    elif "Three" in star_list:
        review_rating = 3
    elif "Four" in star_list:
        review_rating = 4
    elif "Five" in star_list:
        review_rating = 5

    # cover src
    cover = soup.find("div", class_="item active")
    cover_url = urljoin(book_url, cover.img["src"]) if cover else ""

    #On crée un dictionnaire avec les données qu'on a receuillies
    return {
        "url": product_page_url,
        "upc": universal_product_code,
        "title": title,
        "taxed price": price_including_tax,
        "off-tax price": price_excluding_tax,
        "availability": availability,
        "description": description,
        "category": category,
        "review": review_rating,
        "cover": cover_url,
    }

#fonction pour sauvegarder les données dans un fichier csv
#save_csv() prends une liste de dictionnaire + un nom de fichier et l'écris en csv
def save_csv(books_data, filename):
    fieldnames = ["url", "upc", "title", "taxed price", "off-tax price",
                  "availability", "description", "category", "review", "cover"]

    with open(filename, "w", newline="", encoding="utf-8-sig") as csvfile:
        writer = csv.DictWriter(csvfile,
                                fieldnames=fieldnames,
                                delimiter=";",
                                quoting=csv.QUOTE_ALL
                                )
        writer.writeheader()
        writer.writerows(books_data)

#Fonction pour recuperer les catégories
def get_categories():
    #on redefinis l'url grace a la méthode urljoin
    response = requests.get(urljoin(BASE_URL, "index.html"))
    soup = bs(response.text, "html.parser")

    #on récuperes toutes les categories grace a la nav list
    nav_list = soup.find("ul", class_="nav nav-list")
    categories = nav_list.li.ul.find_all("li")

    #on crée une liste de catégories avec les (noms , liens)
    categories_list = []
    for li in categories:
        a = li.find("a")
        name = a.get_text(strip=True)
        href = a["href"]
        full_link = urljoin(BASE_URL, href)
        categories_list.append((name, full_link))

    return categories_list

#Fonction pour scraper la catégorie selectionnée grace a l'url de la catégorie
def scrape_category(category_url, category_name=None):
    page_url = category_url
    books_data = []
    i = 0

    #la boucle while traite la page de notre site puis passe a la page suivante
    while page_url:
        response = requests.get(page_url)
        soup = bs(response.text, "html.parser")

        articles = soup.find_all("article", class_="product_pod")
        #la boucle for traite chaque livre a l'interieur de notre page
        for article in articles:
            link = article.h3.a["href"]
            full_link = urljoin(page_url, link)
            book = extract(full_link)
            books_data.append(book)

            if category_name:
                # création du dossier image pour la catégorie
                cat_dir = IMG_DIR / sanitize_filename(category_name)
                cat_dir.mkdir(parents=True, exist_ok=True)

                # téléchargement des images
                img_url = book["cover"]
                img_path = cat_dir / f"{book['upc']}.jpg"
                download_image(img_url, img_path)

            #on incremente l'indice i pour compter le nombres de livres traités
            i += 1
            # on utilise le modulo pour compter tout les 50 livres traités
            if i % 50 == 0:
                if category_name:
                    print(f"[{category_name}] {i} livres traités")
                else:
                    print(f"{i} livres traités")

        #on definis li-next pour verifier la presence de la balise next sur notre page
        li_next = soup.find("li", class_="next")
        #si la balise est presente on reinjecte le prochain url a notre boucle while
        if li_next:
            next_link = li_next.a["href"]
            page_url = urljoin(page_url, next_link)
        else:
            page_url = None
    #on sauvegarde les données de books_data pour les reutiliser
    return books_data

#Fonction pour uniformiser les noms des fichiers
def sanitize_filename(name):
    return name.lower().replace(" ", "_")

#Fonction pour DL les images
def download_image(image_url, dest_path: Path):
    # Si il n'y a pas d'images on arrete la fonction
    if not image_url:
        return
    # Si le fichier existe deja on ne le telecharge pas
    if dest_path.exists():
        return

    # (stream = True) permet de ne pas charger toute l'image d'un coup
    response = requests.get(image_url, stream=True)
    response.raise_for_status()

    #wb = write binary obligatoire pour une image
    with open(dest_path, "wb") as f:
        # On dl l'image chunk par chunk (8 kb)
        for chunk in response.iter_content(8192):
            #on ignore les chunks vide
            if chunk:
                f.write(chunk)

#Fonction pour nettoyer les fichiers avant la réecriture
def clean_output(mode):
    #selection du mode
    if mode == 'per_category':
        #pour chaque fichier csv catégorie
        for f in CSV_DIR.glob("*.csv"):
            #unlink() supprimes le fichier avant de le réecrire
            f.unlink()

    elif mode == 'all':
        #on cible le fichier books
        f = CSV_DIR / "books.csv"
        #si le fichier existe deja il est supprimé et réecris
        if f.exists():
            f.unlink()


#Fonction pour changer entre le mode "per_category" et "all"
def scrape_site(mode="per_category"):
    cats= get_categories()
    print(f"{len(cats)} categories trouvées")
    #On definis all_books qui seras une liste de dictionnaire de tout nos livres
    all_books=[]

    #boucle for qui vas traiter chaque catégorie mais avec la condition du mode de scrap
    for name, category_url in cats:
        print(f"Scraping category: {name} ({category_url})")
        books_data = scrape_category(category_url, category_name=name)

        #le mode per category cree un csv par categorie
        if mode == "per_category":
            filename = CSV_DIR/ (sanitize_filename(name) + ".csv")
            print(f"Writing: {filename}")
            save_csv(books_data, filename)

        #si mode = "all" alors on regroupes les données
        elif mode == "all":
            #on ajoute les données de books data a la liste globale
            all_books.extend(books_data)

        else:
            raise ValueError(f"Invalid mode: {mode}")

    #le mode all crée un seul csv avec tout nos livres
    if mode == "all":
        filename = CSV_DIR / "books.csv"
        print(f"Writing: {filename}")
        save_csv(all_books, filename)

#fonction principale de notre script
def main():
    print("start")
    print("ROOT_DIR =", ROOT_DIR)
    print("CSV_DIR =", CSV_DIR)

    #sys.argv est une liste d'argument (nom du script, mode choisi)
    #cette ligne précise que si aucun mode n'est choisie le mode par defaut seras "per_category"
    mode=sys.argv[1] if len(sys.argv) > 1 else "per_category"
    print(f"Mode sélectionné : {mode} (per_category | all)")

    #appel de clean_output
    clean_output(mode)

    #appel de scrape_site() avec le mode choisi
    scrape_site(mode)

if __name__ == "__main__":
    main()