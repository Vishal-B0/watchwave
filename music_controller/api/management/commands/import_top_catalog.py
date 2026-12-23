import re

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.catalog_views import OMDbError, _omdb_request
from api.models import MediaItem


TOP_TITLES = {
    MediaItem.Category.MOVIE: [
        ("The Shawshank Redemption", "1994", "Drama"),
        ("The Godfather", "1972", "Crime"),
        ("The Dark Knight", "2008", "Action"),
        ("Inception", "2010", "Sci-Fi"),
        ("Interstellar", "2014", "Sci-Fi"),
        ("Titanic", "1997", "Romance"),
        ("Avatar", "2009", "Sci-Fi"),
        ("Avengers: Endgame", "2019", "Action"),
        ("Avengers: Infinity War", "2018", "Action"),
        ("Spider-Man: No Way Home", "2021", "Action"),
        ("Joker", "2019", "Thriller"),
        ("Fight Club", "1999", "Thriller"),
        ("Forrest Gump", "1994", "Drama"),
        ("The Matrix", "1999", "Sci-Fi"),
        ("Gladiator", "2000", "Action"),
        ("Jurassic Park", "1993", "Adventure"),
        ("The Lord of the Rings: The Fellowship of the Ring", "2001", "Fantasy"),
        ("The Lord of the Rings: The Return of the King", "2003", "Fantasy"),
        ("Harry Potter and the Sorcerer's Stone", "2001", "Fantasy"),
        ("Harry Potter and the Deathly Hallows Part 2", "2011", "Fantasy"),
        ("Pirates of the Caribbean", "2003", "Adventure"),
        ("Iron Man", "2008", "Action"),
        ("Black Panther", "2018", "Action"),
        ("Doctor Strange", "2016", "Fantasy"),
        ("Guardians of the Galaxy", "2014", "Sci-Fi"),
        ("Deadpool", "2016", "Comedy"),
        ("The Lion King", "1994", "Animation"),
        ("Toy Story", "1995", "Animation"),
        ("Coco", "2017", "Animation"),
        ("Frozen", "2013", "Animation"),
        ("Parasite", "2019", "Thriller"),
        ("The Prestige", "2006", "Mystery"),
        ("Whiplash", "2014", "Drama"),
        ("The Wolf of Wall Street", "2013", "Crime"),
        ("Shutter Island", "2010", "Mystery"),
        ("The Green Mile", "1999", "Drama"),
        ("Saving Private Ryan", "1998", "War"),
        ("Dune", "2021", "Sci-Fi"),
        ("Oppenheimer", "2023", "Biography"),
        ("Top Gun: Maverick", "2022", "Action"),
        ("Mad Max: Fury Road", "2015", "Action"),
        ("John Wick", "2014", "Action"),
        ("The Conjuring", "2013", "Horror"),
        ("It", "2017", "Horror"),
        ("The Silence of the Lambs", "1991", "Thriller"),
        ("Your Name", "2016", "Romance"),
        ("Spirited Away", "2001", "Animation"),
        ("RRR", "2022", "Action"),
        ("Baahubali 2", "2017", "Action"),
        ("3 Idiots", "2009", "Comedy"),
    ],
    MediaItem.Category.SERIES: [
        ("Breaking Bad", "2008", "Crime"),
        ("Game of Thrones", "2011", "Fantasy"),
        ("Stranger Things", "2016", "Sci-Fi"),
        ("Money Heist", "2017", "Thriller"),
        ("Dark", "2017", "Mystery"),
        ("The Walking Dead", "2010", "Horror"),
        ("The Last of Us", "2023", "Survival"),
        ("The Boys", "2019", "Superhero"),
        ("Squid Game", "2021", "Thriller"),
        ("Wednesday", "2022", "Mystery"),
        ("Sherlock", "2010", "Crime"),
        ("Peaky Blinders", "2013", "Crime"),
        ("Prison Break", "2005", "Thriller"),
        ("The Witcher", "2019", "Fantasy"),
        ("Vikings", "2013", "Historical"),
        ("The Sopranos", "1999", "Crime"),
        ("Better Call Saul", "2015", "Crime"),
        ("The Wire", "2002", "Crime"),
        ("Chernobyl", "2019", "Drama"),
        ("House of the Dragon", "2022", "Fantasy"),
        ("The Umbrella Academy", "2019", "Sci-Fi"),
        ("Black Mirror", "2011", "Sci-Fi"),
        ("Lucifer", "2016", "Fantasy"),
        ("Dexter", "2006", "Crime"),
        ("Lost", "2004", "Mystery"),
        ("Supernatural", "2005", "Fantasy"),
        ("The 100", "2014", "Sci-Fi"),
        ("Alice in Borderland", "2020", "Survival"),
        ("All of Us Are Dead", "2022", "Zombie"),
        ("Kingdom", "2019", "Zombie"),
        ("The Queen's Gambit", "2020", "Drama"),
        ("The Crown", "2016", "Historical"),
        ("The Office", "2005", "Comedy"),
        ("Friends", "1994", "Comedy"),
        ("How I Met Your Mother", "2005", "Comedy"),
        ("The Big Bang Theory", "2007", "Comedy"),
        ("The Mandalorian", "2019", "Sci-Fi"),
        ("Loki", "2021", "Superhero"),
        ("Daredevil", "2015", "Action"),
        ("The Punisher", "2017", "Action"),
        ("Mirzapur", "2018", "Crime"),
        ("Sacred Games", "2018", "Thriller"),
        ("Paatal Lok", "2020", "Crime"),
        ("Panchayat", "2020", "Comedy"),
        ("The Family Man", "2019", "Thriller"),
        ("Farzi", "2023", "Crime"),
        ("Asur", "2020", "Mystery"),
        ("Kota Factory", "2019", "Drama"),
        ("Aspirants", "2021", "Drama"),
        ("Scam 1992", "2020", "Biography"),
    ],
    MediaItem.Category.ANIME: [
        ("Attack on Titan", "2013", "Action"),
        ("Death Note", "2006", "Thriller"),
        ("Naruto", "2002", "Adventure"),
        ("Naruto Shippuden", "2007", "Action"),
        ("One Piece", "1999", "Adventure"),
        ("Dragon Ball Z", "1989", "Action"),
        ("Dragon Ball Super", "2015", "Action"),
        ("Demon Slayer", "2019", "Action"),
        ("Jujutsu Kaisen", "2020", "Supernatural"),
        ("Solo Leveling", "2024", "Action"),
        ("Bleach", "2004", "Action"),
        ("Fullmetal Alchemist: Brotherhood", "2009", "Fantasy"),
        ("Hunter x Hunter", "2011", "Adventure"),
        ("One Punch Man", "2015", "Comedy"),
        ("Tokyo Ghoul", "2014", "Horror"),
        ("My Hero Academia", "2016", "Superhero"),
        ("Chainsaw Man", "2022", "Horror"),
        ("Sword Art Online", "2012", "Sci-Fi"),
        ("Steins;Gate", "2011", "Sci-Fi"),
        ("Code Geass", "2006", "Mecha"),
        ("Vinland Saga", "2019", "Historical"),
        ("Spy x Family", "2022", "Comedy"),
        ("Haikyuu!!", "2014", "Sports"),
        ("Black Clover", "2017", "Fantasy"),
        ("Mob Psycho 100", "2016", "Supernatural"),
        ("Re:Zero", "2016", "Fantasy"),
        ("Blue Lock", "2022", "Sports"),
        ("Dr. Stone", "2019", "Sci-Fi"),
        ("The Promised Neverland", "2019", "Thriller"),
        ("Neon Genesis Evangelion", "1995", "Mecha"),
        ("Cowboy Bebop", "1998", "Sci-Fi"),
        ("Frieren: Beyond Journey's End", "2023", "Fantasy"),
        ("Your Lie in April", "2014", "Romance"),
        ("Violet Evergarden", "2018", "Drama"),
        ("Assassination Classroom", "2015", "Comedy"),
        ("Parasyte: The Maxim", "2014", "Horror"),
        ("Erased", "2016", "Mystery"),
        ("Noragami", "2014", "Supernatural"),
        ("Akame ga Kill!", "2014", "Action"),
        ("The Seven Deadly Sins", "2014", "Fantasy"),
        ("Kaguya-sama: Love Is War", "2019", "Romance"),
        ("Toradora!", "2008", "Romance"),
        ("Your Name", "2016", "Romance"),
        ("A Silent Voice", "2016", "Drama"),
        ("Spirited Away", "2001", "Fantasy"),
        ("Princess Mononoke", "1997", "Fantasy"),
        ("JoJo's Bizarre Adventure", "2012", "Action"),
        ("Fire Force", "2019", "Action"),
        ("Haibane Renmei", "2002", "Fantasy"),
        ("Death Parade", "2015", "Psychological"),
    ],
}

TITLE_ALIASES = {
    (MediaItem.Category.MOVIE, "Pirates of the Caribbean"):
        "Pirates of the Caribbean: The Curse of the Black Pearl",
    (MediaItem.Category.MOVIE, "Baahubali 2"): "Baahubali 2: The Conclusion",
    (MediaItem.Category.ANIME, "Demon Slayer"): "Demon Slayer: Kimetsu no Yaiba",
    (MediaItem.Category.ANIME, "Re:Zero"): "Re:Zero - Starting Life in Another World",
}

TITLE_IMDB_IDS = {
    (MediaItem.Category.MOVIE, "Spirited Away"): "tt0245429",
    (MediaItem.Category.ANIME, "Spirited Away"): "tt0245429",
}


def _normalized_title(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())


def _year_matches(candidate_year, expected_year):
    return str(candidate_year).startswith(expected_year)


def _title_details(title, year, category):
    imdb_id = TITLE_IMDB_IDS.get((category, title))
    if imdb_id:
        return _omdb_request({"i": imdb_id, "plot": "short"})

    lookup_title = TITLE_ALIASES.get((category, title), title)
    parameters = {"t": lookup_title, "y": year, "plot": "short"}
    if category in {MediaItem.Category.MOVIE, MediaItem.Category.SERIES}:
        parameters["type"] = category
    details = _omdb_request(parameters)
    if details:
        return details

    search = _omdb_request({"s": lookup_title})
    candidates = search.get("Search") or []
    expected_type = {
        MediaItem.Category.MOVIE: "movie",
        MediaItem.Category.SERIES: "series",
    }.get(category)
    matches = [
        item
        for item in candidates
        if item.get("imdbID")
        and (not expected_type or item.get("Type") == expected_type)
        and _normalized_title(item.get("Title", "")) == _normalized_title(lookup_title)
        and _year_matches(item.get("Year", ""), year)
    ]
    if not matches:
        raise CommandError(f'OMDb could not find "{title}" ({year}) in the expected category.')
    return _omdb_request({"i": matches[0]["imdbID"], "plot": "short"})


class Command(BaseCommand):
    help = "Import the supplied top 50 movies, web series, and anime from OMDb."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Check all OMDb records without writing to the database.",
        )

    def handle(self, *args, **options):
        resolved = []
        failures = []
        for category, titles in TOP_TITLES.items():
            if len(titles) != 50:
                raise CommandError(f"{category} must contain exactly 50 titles.")
            for rank, (title, year, genre) in enumerate(titles, start=1):
                try:
                    details = _title_details(title, year, category)
                except (OMDbError, CommandError) as error:
                    failures.append(f"{title} ({year}): {error}")
                    continue

                imdb_id = details.get("imdbID")
                omdb_type = str(details.get("Type") or "").lower()
                if not imdb_id or omdb_type not in {"movie", "series"}:
                    failures.append(f'{title} ({year}): OMDb returned incomplete title details.')
                    continue
                if category == MediaItem.Category.MOVIE and omdb_type != "movie":
                    failures.append(f'{title} ({year}): OMDb did not identify this as a movie.')
                    continue
                if category == MediaItem.Category.SERIES and omdb_type != "series":
                    failures.append(f'{title} ({year}): OMDb did not identify this as a series.')
                    continue
                poster = details.get("Poster")
                plot = details.get("Plot")
                runtime = details.get("Runtime")
                resolved.append({
                    "imdb_id": imdb_id.lower(),
                    "category": category,
                    "top_rank": rank,
                    "omdb_type": omdb_type,
                    "title": str(details.get("Title") or title)[:255],
                    "year": str(details.get("Year") or year)[:24],
                    "genre": genre,
                    "length": "" if runtime in {"N/A", None} else str(runtime)[:64],
                    "poster_url": "" if poster in {"N/A", None} else str(poster)[:500],
                    "synopsis": "" if plot in {"N/A", None} else str(plot),
                })

        if failures:
            details = "\n".join(f"- {failure}" for failure in failures)
            raise CommandError(
                f"OMDb validation failed for {len(failures)} title(s); nothing was imported:\n{details}"
            )

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS(f"Validated {len(resolved)} OMDb titles."))
            return

        created_count = 0
        with transaction.atomic():
            for item_data in resolved:
                _, created = MediaItem.objects.update_or_create(
                    imdb_id=item_data["imdb_id"],
                    category=item_data["category"],
                    defaults=item_data,
                )
                created_count += int(created)

        self.stdout.write(self.style.SUCCESS(
            f"Imported {len(resolved)} ranked titles from OMDb "
            f"({created_count} new, {len(resolved) - created_count} updated)."
        ))
