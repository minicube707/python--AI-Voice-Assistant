from parse.catalog_db import find_track_in_db
from sqlite3 import Connection

def find_track(
        catalog_conn: Connection,
        title: str,
        album: str, 
        artist: str
    ) -> None | list[dict]:
    """Finds a track in the catalog based on the provided metadata.

    If neither a title nor an artist is provided, no track is returned.
    When an artist is provided, the catalog is filtered by artist.
    If a title is also provided, the best matching track is searched among
    the filtered candidates.

    Args:
        catalog_conn (Connection): Connection to the database.
        title (str): The title of the track to find, or `None` if not provided.
        album (str): The album of the track to find, or `None` if not provided.
        artist (str): The artist of the track to find, or `None` if not provided.

    Returns:
        None | list[dict]: The matching track, all sound that corresponding 
        to the request
    """

    if not title and not album and not artist:
        return None

    candidates = find_track_in_db(catalog_conn, title, album, artist)

    if candidates:
        if title:
            #if the title is requested, return only the first song
            return candidates[:1]
        else:
            return candidates

    return None