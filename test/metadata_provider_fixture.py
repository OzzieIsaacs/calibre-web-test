"""Deterministic upstream results for metadata UI tests.

Set CWT_LIVE_METADATA=1 to run those tests against the real providers instead.
"""

from cps.services.Metadata import Metadata, MetaRecord, MetaSourceInfo
import os


provider = __name__.rsplit(".", 1)[-1]
providers = {
    "google": ("google", "Google Books", "https://books.google.com/"),
    "comicvine": ("comicvine", "ComicVine", "https://comicvine.gamespot.com/"),
    "amazon": ("amazon", "Amazon", "https://amazon.com/"),
    "scholar": ("googlescholar", "Google Scholar", "https://scholar.google.com/"),
}

if provider == "scholar":
    from scholarly import scholarly


class Fixture(Metadata):
    __id__, __name__, META_URL = providers[provider]

    def search(self, query, generic_cover="", locale="en"):
        if not self.active:
            return []
        return [
            MetaRecord(
                id=f"{self.__id__}-{index}",
                title=f"{query} {index}",
                authors=["Fixture Author"],
                url=f"{self.META_URL}?id={index}",
                source=MetaSourceInfo(
                    id=self.__id__, description=self.__name__, link=self.META_URL
                ),
                cover=os.environ["CWT_METADATA_COVER_URL"]
                if index == 0 and provider != "scholar" else generic_cover,
                publisher="Fixture Publisher",
                publishedDate="2020-01-01",
                identifiers={self.__id__: str(index)},
            )
            for index in range(10 if provider == "scholar" else 3)
        ]
