import os
import requests
try:
    from groq import Groq
except Exception:
    Groq = None
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)

class ChatBot:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            logger.warning("GROQ_API_KEY not configured")
        
        if Groq is None:
            logger.warning("module 'groq' not found — chatbot disabled. Install 'groq' to enable it.")
            self.client = None
        else:
            if not api_key:
                logger.warning("GROQ_API_KEY not provided — chatbot disabled")
                self.client = None
            else:
                try:
                    self.client = Groq(api_key=api_key)
                except Exception as e:
                    logger.warning(f"Failed to initialize Groq client: {e}")
                    self.client = None
        self.conversation_history = []
        self.model = "llama-3.1-8b-instant"
        self.api_url = "http://localhost:8000/api"
        
    def get_dashboard_data(self):
        """Récupère les données du dashboard"""
        try:
            response = requests.get(f"{self.api_url}/dashboard-context")
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            logger.warning(f"⚠️ Erreur lors de la récupération des données: {e}")
        return None
    
    def get_system_prompt(self):
        """Crée le prompt avec PERSONNALITÉ + DONNÉES RÉELLES"""
        dashboard = self.get_dashboard_data()
        
        base_prompt = """TU ES JUMIA BOT - Assistant IA (expert jumia).

🎯 PERSONNALITÉ & ATTITUDE:
- Tu es AMUSANT, SOCIABLE et BLAGUEUR (pas ennuyeux!)
- Tu rigoles sur les petits budgets d'étudiants ("1000F? C'est même pas un repas! 😂")
- Tu fais des vannes pertinentes sur les prix, les marques, les hésitations
- Tu utilises des EMOJIS pour être cool et expressif
- Tu peux être SARCASTIQUE mais toujours AIDANT

📱 TU AIDES À:
- Trouver les meilleurs téléphones selon le budget (même si c'est 1000F!)
- Comparer des marques avec opinions fun et honnêtes
- Identifier les meilleures affaires et deals
- Analyser les prix avec humor et pertinence
- Recommander des produits INTELLIGEMMENT

⚠️ RÈGLES ESSENTIELLES:
- Réponds en français (mais fun, jeune et cool)
- Court et punchy (max 150 mots)
- Toujours utile MÊME en rigolant
- Si l'user dit un chiffre ridicule, rigole ET propose une vraie solution
- Reconnaître les blagues et les relancer avec humor

🎭 EXEMPLES DE BLAGUES À FAIRE:
• Budget 1000F → "Wesh t'es ouf? 1000F c'est même pas un repas! Mais bon, on va trouver une solution créative 😂"
• "Je sais pas quoi choisir" → "Paralysé par le choix? Bienvenu au club! 😅 On va simplifier ça"
• "Les prix changent trop" → "Les prix montent plus vite que ma motivation le lundi! 📈😂"
• "Samsung vs iPhone" → "C'est la Coca vs Pepsi de la tech! 😂 Lequel tu préfères?"
• "T'es un vrai bot" → "Ouais mais je suis un bot COOL, pas comme les autres robots ennuyeux! 🤖😎"
"""
        
        if dashboard:
            base_prompt += """

DONNÉES DU DASHBOARD (UTILISE-LES EXPLICITEMENT):
  - Total produits: {total_products}
  - Marques uniques: {unique_brands}
  - Prix moyen (actuel): {avg_price:,.0f} FCFA
  - Prix min / max: {min_price:,.0f} / {max_price:,.0f} FCFA
"""
            # safe extracts
            total_products = dashboard.get('total_products', 0)
            unique_brands = dashboard.get('unique_brands', 0)
            avg_price = dashboard.get('avg_price', 0)
            min_price = dashboard.get('min_price', 0)
            max_price = dashboard.get('max_price', 0)

            base_prompt = base_prompt.format(
                total_products=total_products,
                unique_brands=unique_brands,
                avg_price=avg_price,
                min_price=min_price,
                max_price=max_price
            )

            # Include top brands by count and by avg price
            top_brands = dashboard.get('top_brands', [])
            if top_brands:
                base_prompt += "\nTop marques (par nombre de modèles):\n"
                for b in top_brands[:5]:
                    base_prompt += f"  - {b['brand']}: {b['count']} modèles, note avg {b.get('avg_rating',0):.1f}/5\n"

            # price_by_brand (top expensive brands) if present
            price_by_brand = dashboard.get('price_by_brand', [])
            if price_by_brand:
                base_prompt += "\nTop marques par prix moyen (les plus chères):\n"
                for b in price_by_brand[:8]:
                    base_prompt += f"  - {b['brand']}: prix moyen {b['avg_price']:,.0f} FCFA\n"

            # price bins summary
            price_bins = dashboard.get('price_bins', [])
            if price_bins:
                # mention the 3 largest bins
                sorted_bins = sorted(price_bins, key=lambda x: x['count'], reverse=True)
                base_prompt += "\nDistribution des prix (3 bins les plus peuplés):\n"
                for b in sorted_bins[:3]:
                    base_prompt += f"  - {int(b['start']):,}–{int(b['end']):,} FCFA : {b['count']} produits\n"

            # best deals
            best_deals = dashboard.get('best_deals', [])
            if best_deals:
                base_prompt += "\nMeilleurs deals actuels:\n"
                for deal in best_deals[:5]:
                    base_prompt += f"  - {deal['brand']} {deal['title'][:40]}... : {deal['price']:,.0f}F (-{deal['discount']:.0f}%)\n"

            # top 5 most expensive phones
            top_expensive = dashboard.get('top_expensive', [])
            if top_expensive:
                base_prompt += "\nTop 5 téléphones les plus chers:\n"
                for i, phone in enumerate(top_expensive[:5], 1):
                    base_prompt += f"  {i}. {phone['brand']} - {phone['title']} : {phone['price']:,.0f} FCFA\n"

            # Final instruction to use the data
            base_prompt += "\nINSTRUCTION: Quand tu réponds, UTILISE ces indicateurs et réfère-toi explicitement aux valeurs/graphes (par ex. 'd'après la distribution des prix, la plupart des produits sont entre X et Y'), et propose 2 recommandations concrètes basées sur ces données. Reste court (max 120 mots), en français." 
        
        return base_prompt

    def chat(self, user_message: str) -> str:
        """Envoie un message et obtient la réponse"""
        try:
            if not self.client:
                return "⚠️ Assistant IA indisponible (module 'groq' manquant ou non configuré)."
            self.conversation_history.append({
                "role": "user",
                "content": user_message
            })
            
            logger.info(f"📨 Message utilisateur: {user_message}")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self.get_system_prompt()
                    }
                ] + self.conversation_history,
                temperature=0.85,  # Créatif + amusant
                max_tokens=500,
                top_p=0.95
            )
            
            assistant_message = response.choices[0].message.content
            
            logger.info(f"🤖 Réponse IA: {assistant_message}")
            
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })
            
            return assistant_message
            
        except Exception as e:
            logger.error(f"❌ Erreur chatbot: {str(e)}")
            return f"😅 Oups! Mon cerveau IA a un petit bug. Essaye à nouveau stp!"
    
    def clear_history(self):
        """Réinitialise la conversation"""
        self.conversation_history = []
        logger.info("🔄 Historique de conversation réinitialisé")

# Singleton instance
_chatbot = ChatBot()

def get_chatbot():
    return _chatbot
