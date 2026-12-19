"""Exécuter la première phase : collecte, extraction et contrôles."""
from collect import collect
from parse import parse_all

if __name__ == '__main__':
    collect()
    parse_all()
    from quality import quality
    quality()
