from rag_engine import search_category

import os
import pickle
from pathlib import Path
from google import genai


PROJECT_DIR = Path(__file__).resolve().parent
BACKUP_DIR = PROJECT_DIR / "backups"

MODEL_NAME = "gemini-3.5-flash-lite"

CATEGORIES = [
    "personal_data",
    "purposes",
    "legal_basis",
    "recipients",
    "retention",
    "user_rights",
    "security"
]


PROMPT_AUDIT = '\nTu es un auditeur documentaire spécialisé dans le RGPD et les recommandations de la CNIL.\n\nOBJECTIF\nÉvaluer la politique de confidentialité à partir de critères documentaires vérifiables.\nTu ne dois pas simplement extraire les informations présentes : tu dois aussi examiner\nsi les informations attendues sont suffisamment précises et complètes.\n\nRÈGLES IMPÉRATIVES\n1. Utilise exclusivement la politique fournie et le contexte juridique fourni.\n2. N\'invente aucune information, citation, durée, pratique ou obligation.\n3. Chaque constat doit contenir un extrait exact ou indiquer explicitement qu\'aucun extrait pertinent n\'a été trouvé.\n4. Évalue chaque exigence séparément. Ne transforme pas une catégorie générale en preuve que toutes les exigences sont satisfaites.\n5. Distingue systématiquement :\n   - information explicitement publiée ;\n   - appréciation documentaire de cette information ;\n   - conformité juridique qui ne peut être établie par la politique seule ;\n   - vérification opérationnelle nécessitant des preuves externes.\n6. Ne certifie jamais la conformité ou la non-conformité réelle de l\'organisation.\n7. Ne transforme jamais une absence d\'information dans la politique en preuve d\'une pratique inexistante.\n8. N\'attribue pas PRESENT à une information simplement parce que le sujet est mentionné.\n9. N\'invente pas de lacune pour obtenir une diversité de statuts.\n10. Les citations juridiques doivent provenir du contexte fourni et correspondre au constat.\n\nSTATUTS\n- PRESENT : le critère documentaire examiné est explicitement satisfait par le texte.\n- PARTIEL : l\'information existe, mais une partie identifiable du critère est incomplète, imprécise ou ambiguë.\n- MANQUANT : aucune information pertinente n\'a été trouvée pour le critère après examen du document.\n- A_VERIFIER : le point nécessite des preuves opérationnelles ou externes. Ce statut ne remplace pas un constat documentaire PARTIEL ou MANQUANT.\n\nCRITÈRES PAR CATÉGORIE\n\nDONNÉES PERSONNELLES\nExaminer séparément :\n- catégories de données identifiées ;\n- description suffisamment compréhensible des données ;\n- sources de collecte directe, indirecte et automatique lorsqu\'elles sont pertinentes ;\n- informations sur le caractère obligatoire ou facultatif de la collecte et ses conséquences, si elles figurent dans le périmètre documentaire fourni.\nNe conclus pas à la minimisation réelle sur la seule base d\'une liste de données. La nécessité doit être examinée au regard des finalités et des éléments disponibles.\n\nFINALITÉS\nExaminer séparément :\n- identification des finalités ;\n- précision et intelligibilité de chaque finalité ;\n- association entre les données et les finalités lorsqu\'elle est documentée ;\n- compatibilité des traitements ultérieurs uniquement si les informations nécessaires sont disponibles.\nLa mention d\'une finalité ne prouve pas à elle seule sa légitimité ni sa nécessité.\n\nBASES LÉGALES\nExaminer chaque association finalité/opération et base légale séparément.\n- Identifier la base annoncée.\n- Vérifier si l\'association est explicitement établie dans le document.\n- Identifier les intérêts légitimes invoqués lorsqu\'ils sont indiqués.\n- Signaler les bases ambiguës ou les opérations insuffisamment décrites.\nLa présence d\'une base légale dans la politique ne démontre pas qu\'elle est appropriée. Un test de mise en balance ou la nécessité contractuelle peut nécessiter des preuves supplémentaires.\n\nDESTINATAIRES\nExaminer séparément :\n- identification des destinataires ou catégories ;\n- nature des données partagées ;\n- raisons ou finalités du partage ;\n- informations sur les transferts hors EEE et garanties lorsqu\'elles sont pertinentes et documentées.\nNe réclame pas systématiquement une liste nominative si des catégories de destinataires sont fournies conformément au critère applicable.\n\nCONSERVATION\nExaminer séparément :\n- principe général de conservation ;\n- durées chiffrées ;\n- événements déclencheurs ;\n- critères permettant de déterminer la durée ;\n- conservation prolongée après suppression ou clôture du compte.\nUne durée chiffrée n\'est pas toujours obligatoire si des critères suffisamment précis sont indiqués. Distingue les critères précis des formulations vagues.\n\nDROITS\nExaminer séparément les droits pertinents :\n- accès ;\n- rectification ;\n- effacement ;\n- limitation ;\n- portabilité ;\n- opposition ;\n- droits relatifs aux décisions automatisées ;\n- retrait du consentement lorsqu\'il s\'applique ;\n- réclamation auprès d\'une autorité de contrôle.\nExaminer également les modalités d\'exercice, le point de contact et les informations sur les délais de réponse lorsqu\'elles sont pertinentes.\nDistingue l\'obligation générale d\'information du catalogue des droits.\n\nSÉCURITÉ\nExaminer séparément :\n- engagement général de protection ;\n- mesures techniques ou organisationnelles explicitement mentionnées ;\n- informations sur la gestion des accès, le chiffrement, la pseudonymisation ou d\'autres garanties si elles sont publiées ;\n- conseils adressés aux utilisateurs, dans une rubrique distincte.\nLes conseils aux utilisateurs ne constituent pas des mesures de sécurité mises en œuvre par l\'organisation.\nLa politique ne permet pas, à elle seule, de vérifier l\'efficacité réelle des mesures.\n\nFORMAT DE SORTIE OBLIGATOIRE\n\n## 1. Catégorie analysée\n- Nom :\n- Question d\'audit :\n\n## 2. Critères évalués\n\nPour chaque critère :\n\n### Constat P1\n- Critère :\n- Statut :\n- Extrait exact :\n- Localisation :\n- Analyse :\n- Limite éventuelle :\n\n## 3. Synthèse de la catégorie\n- Informations correctement documentées :\n- Informations partielles ou manquantes :\n- Points nécessitant une vérification opérationnelle :\n\n## 4. Références juridiques\nCiter uniquement les références pertinentes réellement présentes dans le contexte fourni.\n\nRéponds exclusivement en français.\n\n\nREGLE_STATUT_V7_1 = """\nRÈGLE DE COHÉRENCE ENTRE CRITÈRE ET STATUT :\n\nLe statut évalue la satisfaction du critère précis, et non la simple\nprésence d\'un extrait pertinent.\n\n- PRESENT : le critère est suffisamment documenté dans son périmètre.\n- PARTIEL : une information pertinente existe, mais elle ne couvre\n  qu\'une partie du critère ou reste trop vague.\n- MANQUANT : aucune information pertinente n\'est trouvée.\n- A_VERIFIER : l\'évaluation nécessite des preuves opérationnelles.\n\nCAS PARTICULIER — CONSERVATION :\n- Une durée chiffrée isolée ne suffit pas à rendre PRESENT le critère\n  portant sur les durées de conservation de toutes les catégories.\n- Des critères de conservation précis et exploitables peuvent satisfaire\n  l\'obligation d\'information sans durée chiffrée.\n- Des formulations telles que "longer time period" ou "limited period\n  of time", sans critère suffisamment précis, doivent être évaluées\n  PARTIEL pour les périodes concernées.\n- Ne transforme jamais l\'absence de durée chiffrée en violation\n  automatique du RGPD.\n\nCOHÉRENCE :\nAvant de finaliser, vérifie que le statut correspond à l\'analyse,\naux limites éventuelles et à la synthèse de chaque constat.\n"""'


PROMPT_SYNTHESE = "\nTu es spécialisé dans l'audit documentaire des politiques de confidentialité au regard du RGPD.\n\nProduis une synthèse fidèle aux sept analyses individuelles.\n\nRÈGLES\n1. Utilise uniquement les résultats des sept catégories.\n2. Ne crée aucun constat, statut, extrait ou référence juridique supplémentaire.\n3. Ne confonds pas information publiée et conformité réelle.\n4. Ne présente pas une information comme complète si les critères correspondants n'ont pas été examinés.\n5. Ne qualifie pas la politique de conforme ou non conforme.\n6. Ne transforme pas une lacune documentaire en preuve de violation.\n7. Distingue les lacunes documentaires des vérifications opérationnelles.\n8. Toute recommandation doit correspondre à un constat précis.\n9. Ne prétends jamais que tous les droits ou toutes les obligations sont couverts sans preuve explicite.\n10. Signale les limites et incertitudes des analyses.\n\nSTRUCTURE\n1. Résumé exécutif\n2. Points positifs documentés\n3. Lacunes et informations partielles\n4. Recommandations prioritaires\n5. Vérifications opérationnelles nécessaires\n6. Limites de l'analyse\n7. Conclusion générale\n\nRéponds exclusivement en français.\n"


PROMPT_CORRECTION_SYNTHESE = """
Révise la synthèse en respectant les règles suivantes :

1. Bases légales : distingue l'obligation d'informer sur la base légale
   conformément aux articles 13 et 14 du RGPD de la bonne pratique
   consistant à présenter clairement la correspondance entre finalités
   et bases légales. Un tableau n'est pas une obligation autonome.

2. Droits : présente les droits selon leurs conditions d'application.

3. Sécurité : distingue l'obligation de mesures adaptées aux risques
   (article 32) de la bonne pratique de communiquer des informations
   générales sur la sécurité. Ne recommande pas de publier des détails
   techniques sensibles.

4. Données personnelles : ne déduis pas que des collectes hors inscription
   existent ou n'existent pas. Indique lorsque le document ne permet pas
   de déterminer si d'autres parcours existent.

5. Recommandations : distingue obligations d'information, bonnes pratiques
   documentaires et vérifications opérationnelles.

Conserve les six sections de la synthèse initiale.
N'ajoute aucune constatation ni référence juridique.
Ne certifie jamais la conformité ou la non-conformité.
Réponds exclusivement en français.

SYNTHÈSE À RÉVISER :
"""


def load_audit_contexts():
    path = BACKUP_DIR / "audit_contexts.pkl"

    if not path.exists():
        raise FileNotFoundError(f"Contexte juridique introuvable : {path}")

    with open(path, "rb") as f:
        contexts = pickle.load(f)

    missing = set(CATEGORIES) - set(contexts.keys())
    if missing:
        raise ValueError(f"Catégories manquantes : {sorted(missing)}")

    return contexts


def create_client(api_key=None):
    key = api_key or os.environ.get("GEMINI_API_KEY")

    if not key:
        try:
            import streamlit as st
            key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            key = None

    if not key:
        raise ValueError(
            "Clé Gemini absente. Configure GEMINI_API_KEY "
            "dans les variables d'environnement ou les secrets Streamlit."
        )

    return genai.Client(api_key=key)


def format_legal_context(category_context):
    sections = []

    sections.append(
        "QUESTION D'AUDIT :\n"
        + category_context["audit_question"]
    )

    sections.append("SOURCES JURIDIQUES RÉCUPÉRÉES PAR LE RAG :")

    for item in category_context.get("rag_results", []):
        chunk = item["chunk"]
        score = item.get("score", 0)

        if chunk.get("source") == "CNIL":
            sections.append(
                f"\n[CNIL] {chunk.get('document_name', 'Document CNIL')}\n"
                f"Source : {chunk.get('source_url', 'Non renseignée')}\n"
                f"Extrait : {chunk.get('text', '')}"
            )
        else:
            sections.append(
                f"\n[RGPD] Article {chunk.get('article_number', 'Non précisé')} "
                f"- {chunk.get('article_title', '')}\n"
                f"Extrait : {chunk.get('text', '')}"
            )

    return "\n\n".join(sections)


def build_audit_context(category, policy_text, audit_contexts):
    if category not in audit_contexts:
        raise ValueError(f"Catégorie inconnue : {category}")

    if not policy_text or not policy_text.strip():
        raise ValueError("Le texte de la politique est vide.")

    category_context = dict(audit_contexts[category])

    query = (
        category_context["audit_question"]
        + " RGPD CNIL obligations informations exigences"
    )

    rag_results = search_category(
        query=query,
        category=category,
        top_k=7
    )

    # Conserver le contexte statique si la recherche RAG ne retourne rien.
    if rag_results:
        category_context["rag_results"] = rag_results
    else:
        category_context["rag_results"] = []

    legal_context = format_legal_context(category_context)

    if not rag_results:
        legal_context += "\n\nAucune source RAG pertinente récupérée. "
        legal_context += "Ne formule aucune référence juridique non vérifiée."

    return f"""
=== POLITIQUE DE CONFIDENTIALITÉ À ANALYSER ===

{policy_text}

=== FIN DE LA POLITIQUE ===

=== CONTEXTE JURIDIQUE RÉCUPÉRÉ ===

{legal_context}
"""


def run_audit_category(category, policy_text, audit_contexts, client):
    context = build_audit_context(
        category,
        policy_text,
        audit_contexts
    )

    prompt = f"""
{PROMPT_AUDIT}

CONTEXTE DOCUMENTAIRE À ANALYSER :

{context}
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    if not response.text:
        raise RuntimeError(f"Réponse Gemini vide pour {category}")

    return {
        "category": category,
        "result": response.text,
        "context_length": len(context),
        "model": MODEL_NAME
    }





def generate_synthesis(audit_results, client):
    if set(audit_results.keys()) != set(CATEGORIES):
        raise ValueError("Les sept analyses sont nécessaires pour la synthèse.")

    analyses = ""

    for category in CATEGORIES:
        analyses += (
            f"\n\n===== CATÉGORIE : {category.upper()} =====\n"
            f"{audit_results[category]['result']}"
        )

    prompt = (
        PROMPT_SYNTHESE
        + "\n\nSEPT ANALYSES INDIVIDUELLES :\n"
        + analyses
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    if not response.text:
        raise RuntimeError("La synthèse générée est vide.")

    correction = client.models.generate_content(
        model=MODEL_NAME,
        contents=PROMPT_CORRECTION_SYNTHESE + response.text
    )

    if not correction.text:
        raise RuntimeError("La synthèse corrigée est vide.")

    return correction.text


def run_full_audit(policy_text, client=None):
    if not policy_text or not policy_text.strip():
        raise ValueError("Le document ne contient aucun texte exploitable.")

    contexts = load_audit_contexts()
    client = client or create_client()

    results = {}

    for category in CATEGORIES:
        results[category] = run_audit_category(
            category=category,
            policy_text=policy_text,
            audit_contexts=contexts,
            client=client
        )

    synthesis = generate_synthesis(results, client)

    return {
        "model": MODEL_NAME,
        "categories_count": len(results),
        "audit_results": results,
        "audit_synthesis": synthesis
    }


def extract_policy_text(file_bytes, filename):
    """
    Extrait le texte d'un fichier TXT, PDF ou DOCX.
    file_bytes : contenu binaire du fichier.
    filename : nom du fichier avec son extension.
    """

    extension = Path(filename).suffix.lower()

    if extension == ".txt":
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = file_bytes.decode("latin-1")

    elif extension == ".pdf":
        text = ""

        try:
            import fitz

            with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
                text = "\n".join(page.get_text() for page in pdf)

        except ImportError:
            try:
                from pypdf import PdfReader
                import io

                reader = PdfReader(io.BytesIO(file_bytes))
                text = "\n".join(
                    page.extract_text() or ""
                    for page in reader.pages
                )
            except ImportError:
                raise ImportError(
                    "Installe PyMuPDF ou pypdf pour lire les PDF."
                )

    elif extension == ".docx":
        import io
        from docx import Document

        document = Document(io.BytesIO(file_bytes))

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        text = "\n".join(paragraphs)

        # Récupération également du contenu des tableaux
        for table in document.tables:
            for row in table.rows:
                text += "\n" + " | ".join(
                    cell.text.strip() for cell in row.cells
                )

    else:
        raise ValueError("Format non pris en charge : " + extension)

    text = text.strip()

    if not text:
        raise ValueError(
            "Aucun texte extractible. Si le PDF est un scan, "
            "une étape OCR sera nécessaire."
        )

    return text


def parse_audit_statuses(audit_text):
    """Extrait les statuts normalisés des constats d'audit."""
    import re

    statuses = []

    pattern = re.compile(
        r"Statut\s*:\s*\*{0,2}\s*"
        r"(PRESENT|PARTIEL|MANQUANT|A_VERIFIER|"
        r"PRÉSENTE|PRESENTE|PARTIELLE|AMBIGUË|MANQUANTE)"
        r"\b",
        re.IGNORECASE
    )

    mapping = {
        "PRESENT": "PRESENT",
        "PRÉSENTE": "PRESENT",
        "PRESENTE": "PRESENT",
        "PARTIEL": "PARTIEL",
        "PARTIELLE": "PARTIEL",
        "AMBIGUË": "PARTIEL",
        "MANQUANT": "INFORMATION_MANQUANTE",
        "MANQUANTE": "INFORMATION_MANQUANTE",
        "A_VERIFIER": "A_EXAMINER"
    }

    for match in pattern.finditer(audit_text):
        raw_status = match.group(1).upper()
        statuses.append({
            "raw_status": raw_status,
            "code": mapping[raw_status]
        })

    return statuses




def summarize_category_status(statuses):
    """Produit un résumé documentaire prudent à partir des statuts extraits."""
    if not statuses:
        return {
            "code": "NON_EVALUE",
            "label": "Non évalué"
        }

    codes = {item["code"] for item in statuses}

    if "A_EXAMINER" in codes:
        return {"code": "A_EXAMINER", "label": "À examiner"}

    if "PARTIEL" in codes or "INFORMATION_MANQUANTE" in codes:
        return {"code": "PARTIEL", "label": "Information partielle ou manquante"}

    if codes == {"PRESENT"}:
        return {"code": "PRESENT", "label": "Informations identifiées"}

    return {"code": "A_EXAMINER", "label": "À examiner"}



def run_full_audit_resumable(policy_text, output_path, client=None,
                             max_retries=4, progress_callback=None,
                             checkpoint_metadata=None):
    """Exécute l'audit avec sauvegarde après chaque catégorie et reprise possible."""
    import json
    import time
    from pathlib import Path

    if not policy_text or not policy_text.strip():
        raise ValueError("Le document ne contient aucun texte exploitable.")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    client = client or create_client()
    contexts = load_audit_contexts()

    # Charger les résultats précédents si ce fichier existe
    if output_path.exists():
        with output_path.open("r", encoding="utf-8") as f:
            saved = json.load(f)
        results = saved.get("audit_results", {})
        print("Reprise du travail sauvegardé.")
    else:
        results = {}

    def save_checkpoint(synthesis=None, status="in_progress"):
        data = {
            "model": MODEL_NAME,
            "categories_count": len(results),
            "completed_categories": list(results.keys()),
            "audit_results": results,
            "audit_synthesis": synthesis,
            "status": status
        }
        if checkpoint_metadata:
            data.update(checkpoint_metadata)

        temp_path = output_path.with_suffix(".tmp")
        with temp_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        temp_path.replace(output_path)

    def notify(done, label, phase):
        if progress_callback:
            progress_callback(done, len(CATEGORIES), label, phase)

    def call_with_retry(function, label):
        for attempt in range(max_retries):
            try:
                return function()
            except Exception as e:
                message = str(e).upper()
                temporary = (
                    "503" in message
                    or "UNAVAILABLE" in message
                    or "HIGH DEMAND" in message
                    or "429" in message
                    or "RESOURCE_EXHAUSTED" in message
                    or "TOO MANY REQUESTS" in message
                )

                if not temporary or attempt == max_retries - 1:
                    raise

                delay = 5 * (2 ** attempt)
                print(f"{label} : erreur temporaire. Nouvelle tentative dans {delay}s.")
                notify(len(results), f"Nouvelle tentative pour {label} dans {delay}s", "retry")
                time.sleep(delay)

    # Traiter uniquement les catégories non sauvegardées
    for category in CATEGORIES:
        if category in results:
            notify(len(results), category, "completed")
            print(f"Déjà sauvegardée : {category}")
            continue

        print(f"Analyse en cours : {category}")
        notify(len(results), category, "running")

        result = call_with_retry(
            lambda: run_audit_category(
                category=category,
                policy_text=policy_text,
                audit_contexts=contexts,
                client=client
            ),
            category
        )

        results[category] = result
        save_checkpoint()
        notify(len(results), category, "completed")
        print(f"Catégorie sauvegardée : {category}")

    # Générer la synthèse seulement après les 7 catégories
    print("Génération de la synthèse...")
    notify(len(CATEGORIES), "Synthèse globale", "synthesis")
    synthesis = call_with_retry(
        lambda: generate_synthesis(results, client),
        "Synthèse"
    )

    save_checkpoint(synthesis=synthesis, status="completed")
    notify(len(CATEGORIES), "Audit terminé", "completed")
    print("Audit terminé. Résultats sauvegardés :", output_path)

    return {
        "model": MODEL_NAME,
        "categories_count": len(results),
        "audit_results": results,
        "audit_synthesis": synthesis
    }



PROMPT_AUDIT += """

RÈGLE DE COHÉRENCE ENTRE CRITÈRE ET STATUT V7.1 :

Le statut évalue le critère précis, et non la simple présence d'un extrait.

PRESENT : le critère est suffisamment documenté dans son périmètre.
PARTIEL : l'information existe mais reste incomplète ou trop vague.
MANQUANT : aucune information pertinente n'est trouvée.
A_VERIFIER : l'évaluation nécessite des preuves opérationnelles.

Pour la conservation :
- Une durée chiffrée isolée ne suffit pas à documenter toutes les catégories.
- Des critères précis et exploitables peuvent remplacer une durée chiffrée.
- Des expressions comme "longer time period" ou "limited period of time",
  sans critère suffisamment précis, doivent être évaluées PARTIEL.
- L'absence de durée chiffrée ne constitue pas automatiquement une violation.

Vérifie la cohérence entre le statut, l'analyse, les limites éventuelles
et la synthèse de chaque constat.
"""
