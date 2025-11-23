#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script pour trier automatiquement les fichiers du bureau par type
Créé par sambo
"""

import os
import sys
import shutil
import hashlib
from pathlib import Path
from collections import defaultdict

# Configurer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Définir les catégories de fichiers
CATEGORIES = {
    'Images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.ico', '.tiff', '.tif'],
    'Videos': ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v'],
    'Musique': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a'],
    'Documents': ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.rtf', '.odt', '.ods'],
    'Archives': ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz'],
    'Executables': ['.exe', '.msi', '.bat', '.cmd', '.ps1', '.lnk'],
    'Code': ['.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.cs', '.php', '.rb', '.go', '.rs'],
    'Feuilles_de_calcul': ['.csv', '.xls', '.xlsx', '.ods'],
    'Presentations': ['.ppt', '.pptx', '.odp'],
    'Autres': []  # Pour les fichiers sans extension ou extension inconnue
}

def obtenir_chemin_bureau():
    """Obtient le chemin du bureau de l'utilisateur"""
    return Path.home() / 'Desktop'

def obtenir_categorie_fichier(extension):
    """Détermine la catégorie d'un fichier selon son extension"""
    extension_lower = extension.lower()
    
    for categorie, extensions in CATEGORIES.items():
        if extension_lower in extensions:
            return categorie
    
    return 'Autres'

def est_fichier_temporaire(nom_fichier, extension):
    """Vérifie si un fichier est un fichier temporaire"""
    nom_lower = nom_fichier.lower()
    extensions_temp = ['.tmp', '.temp', '.log', '.cache', '.bak', '.old', '.swp']
    
    # Vérifier l'extension
    if extension.lower() in extensions_temp:
        return True
    
    # Vérifier le nom (commence souvent par ~ ou se termine par .tmp)
    if nom_lower.startswith('~') or nom_lower.endswith('.tmp') or nom_lower.endswith('.temp'):
        return True
    
    return False

def est_fichier_inutile(nom_fichier):
    """Vérifie si un fichier est inutile (système Windows)"""
    nom_lower = nom_fichier.lower()
    fichiers_inutiles = ['desktop.ini', 'thumbs.db', '.ds_store', 'ehthumbs.db']
    
    return nom_lower in fichiers_inutiles

def calculer_hash_fichier(chemin_fichier):
    """Calcule le hash MD5 d'un fichier pour détecter les doublons"""
    try:
        hash_md5 = hashlib.md5()
        with open(chemin_fichier, "rb") as f:
            # Lire par chunks pour les gros fichiers
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception:
        return None

def nettoyer_fichiers(bureau):
    """Nettoie les fichiers temporaires, inutiles et les doublons"""
    fichiers_supprimes = {
        'temporaires': 0,
        'inutiles': 0,
        'doublons': 0
    }
    
    fichiers_par_hash = defaultdict(list)
    fichiers_a_traiter = []
    
    print("\n[NETTOYAGE] Analyse des fichiers...")
    print("-" * 50)
    
    # Première passe : identifier les fichiers temporaires et inutiles
    for item in bureau.iterdir():
        if item.is_file():
            extension = item.suffix.lower() if item.suffix else ''
            nom_fichier_lower = item.name.lower()
            if nom_fichier_lower.endswith('.lnk'):
                extension = '.lnk'
            
            # Supprimer les fichiers temporaires
            if est_fichier_temporaire(item.name, extension):
                try:
                    item.unlink()
                    fichiers_supprimes['temporaires'] += 1
                    print(f"[SUPPRIME] Fichier temporaire: {item.name}")
                except Exception as e:
                    print(f"[ERREUR] Impossible de supprimer {item.name}: {str(e)}")
                continue
            
            # Supprimer les fichiers inutiles
            if est_fichier_inutile(item.name):
                try:
                    item.unlink()
                    fichiers_supprimes['inutiles'] += 1
                    print(f"[SUPPRIME] Fichier inutile: {item.name}")
                except Exception as e:
                    print(f"[ERREUR] Impossible de supprimer {item.name}: {str(e)}")
                continue
            
            # Pour les autres fichiers, calculer le hash pour détecter les doublons
            fichiers_a_traiter.append(item)
    
    # Deuxième passe : détecter les doublons par hash
    print("\n[DOUBLONS] Recherche des fichiers en double...")
    print("-" * 50)
    
    for item in fichiers_a_traiter:
        try:
            file_hash = calculer_hash_fichier(item)
            if file_hash:
                fichiers_par_hash[file_hash].append(item)
        except Exception:
            pass
    
    # Supprimer les doublons (garder le premier, supprimer les autres)
    for file_hash, fichiers in fichiers_par_hash.items():
        if len(fichiers) > 1:
            # Trier par date de modification (garder le plus récent)
            fichiers.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            # Garder le premier (le plus récent), supprimer les autres
            for doublon in fichiers[1:]:
                try:
                    doublon.unlink()
                    fichiers_supprimes['doublons'] += 1
                    print(f"[SUPPRIME] Doublon: {doublon.name}")
                except Exception as e:
                    print(f"[ERREUR] Impossible de supprimer le doublon {doublon.name}: {str(e)}")
    
    # Afficher le résumé du nettoyage
    if fichiers_supprimes['temporaires'] > 0 or fichiers_supprimes['inutiles'] > 0 or fichiers_supprimes['doublons'] > 0:
        print("\n" + "-" * 50)
        print("Resume du nettoyage:")
        if fichiers_supprimes['temporaires'] > 0:
            print(f"  Fichiers temporaires supprimes: {fichiers_supprimes['temporaires']}")
        if fichiers_supprimes['inutiles'] > 0:
            print(f"  Fichiers inutiles supprimes: {fichiers_supprimes['inutiles']}")
        if fichiers_supprimes['doublons'] > 0:
            print(f"  Doublons supprimes: {fichiers_supprimes['doublons']}")
        total_supprime = sum(fichiers_supprimes.values())
        print(f"  Total: {total_supprime} fichier(s) supprime(s)")
    else:
        print("\n[Aucun fichier a nettoyer]")
    
    print("-" * 50)

def supprimer_dossiers_vides(bureau):
    """Supprime récursivement tous les dossiers vides"""
    dossiers_supprimes = 0
    dossiers_supprimes_liste = []
    
    print("\n[NETTOYAGE] Recherche des dossiers vides...")
    print("-" * 50)
    
    def est_dossier_vide(chemin_dossier):
        """Vérifie si un dossier est vide (pas de fichiers ni de sous-dossiers)"""
        try:
            # Vérifier s'il y a des éléments dans le dossier
            elements = list(chemin_dossier.iterdir())
            return len(elements) == 0
        except (PermissionError, OSError):
            return False
    
    def supprimer_dossiers_vides_recursif(chemin_dossier):
        """Supprime récursivement les dossiers vides en commençant par les plus profonds"""
        nonlocal dossiers_supprimes
        
        if not chemin_dossier.is_dir():
            return
        
        try:
            # Parcourir tous les sous-dossiers d'abord (récursif)
            sous_dossiers = [item for item in chemin_dossier.iterdir() if item.is_dir()]
            for sous_dossier in sous_dossiers:
                supprimer_dossiers_vides_recursif(sous_dossier)
            
            # Après avoir nettoyé les sous-dossiers, vérifier si ce dossier est maintenant vide
            if est_dossier_vide(chemin_dossier):
                try:
                    chemin_dossier.rmdir()
                    dossiers_supprimes += 1
                    dossiers_supprimes_liste.append(str(chemin_dossier.relative_to(bureau)))
                    print(f"[SUPPRIME] Dossier vide: {chemin_dossier.relative_to(bureau)}")
                except (PermissionError, OSError) as e:
                    print(f"[ERREUR] Impossible de supprimer {chemin_dossier.relative_to(bureau)}: {str(e)}")
        except (PermissionError, OSError):
            pass
    
    # Parcourir tous les dossiers du bureau (sauf le bureau lui-même)
    dossiers_bureau = [item for item in bureau.iterdir() if item.is_dir()]
    for dossier in dossiers_bureau:
        supprimer_dossiers_vides_recursif(dossier)
    
    # Afficher le résumé
    if dossiers_supprimes > 0:
        print("\n" + "-" * 50)
        print(f"Resume: {dossiers_supprimes} dossier(s) vide(s) supprime(s)")
        print("-" * 50)
    else:
        print("\n[Aucun dossier vide a supprimer]")
        print("-" * 50)

def trier_fichiers_bureau():
    """Trie tous les fichiers du bureau dans des dossiers appropriés"""
    bureau = obtenir_chemin_bureau()
    
    if not bureau.exists():
        print(f"Erreur: Le dossier Bureau ({bureau}) n'existe pas.")
        return
    
    print("=" * 50)
    print("Script de triage automatique du bureau")
    print("Cree par sambo")
    print("=" * 50)
    print(f"\nTriage des fichiers dans: {bureau}")
    print("-" * 50)
    
    # Nettoyer les fichiers temporaires, inutiles et les doublons
    nettoyer_fichiers(bureau)
    
    # Compteurs
    fichiers_deplaces = defaultdict(int)
    erreurs = []
    
    # Parcourir tous les fichiers du bureau
    for item in bureau.iterdir():
        # Ignorer les dossiers et ne traiter que les fichiers
        if item.is_file():
            # Obtenir l'extension du fichier
            extension = item.suffix.lower() if item.suffix else ''
            
            # Vérifier explicitement les raccourcis Windows (.lnk)
            # Parfois l'extension peut ne pas être détectée correctement par Path
            nom_fichier_lower = item.name.lower()
            if nom_fichier_lower.endswith('.lnk'):
                extension = '.lnk'
            
            categorie = obtenir_categorie_fichier(extension)
            
            # Créer le dossier de catégorie s'il n'existe pas
            dossier_categorie = bureau / categorie
            dossier_categorie.mkdir(exist_ok=True)
            
            # Chemin de destination
            destination = dossier_categorie / item.name
            
            # Vérifier si le fichier existe déjà dans la destination
            if destination.exists():
                # Ajouter un numéro au nom du fichier
                base_name = item.stem
                counter = 1
                while destination.exists():
                    new_name = f"{base_name}_{counter}{extension}"
                    destination = dossier_categorie / new_name
                    counter += 1
            
            try:
                # Déplacer le fichier
                shutil.move(str(item), str(destination))
                fichiers_deplaces[categorie] += 1
                print(f"[OK] {item.name} -> {categorie}/")
            except Exception as e:
                erreur_msg = f"Erreur lors du déplacement de {item.name}: {str(e)}"
                erreurs.append(erreur_msg)
                print(f"[ERREUR] {erreur_msg}")
    
    # Afficher le résumé
    print("-" * 50)
    print("\nRésumé du triage:")
    total = 0
    for categorie, nombre in fichiers_deplaces.items():
        if nombre > 0:
            print(f"  {categorie}: {nombre} fichier(s)")
            total += nombre
    
    print(f"\nTotal: {total} fichier(s) déplacé(s)")
    
    if erreurs:
        print(f"\n{len(erreurs)} erreur(s) rencontrée(s):")
        for erreur in erreurs:
            print(f"  - {erreur}")
    
    # Supprimer les dossiers vides après le triage
    supprimer_dossiers_vides(bureau)

if __name__ == "__main__":
    try:
        trier_fichiers_bureau()
        print("\n[OK] Triage termine avec succes!")
    except KeyboardInterrupt:
        print("\n\nTriage interrompu par l'utilisateur.")
    except Exception as e:
        print(f"\n[ERREUR] Erreur inattendue: {str(e)}")

