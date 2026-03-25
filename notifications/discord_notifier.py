from discord_webhook import DiscordWebhook, DiscordEmbed
from datetime import datetime
from utils.logger import logger
import config


class DiscordNotifier:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
        self.enabled = bool(webhook_url)
        
        if not self.enabled:
            logger.warning("[DISCORD] Webhook URL non config")

    def _send(self, embed: DiscordEmbed, content: str = ""):
        if not self.enabled:
            return
        
        try:
            webhook = DiscordWebhook(url=self.webhook_url, content=content)
            webhook.add_embed(embed)
            response = webhook.execute()
            
            if response.status_code not in (200, 204):
                logger.error(f"[DISCORD] Erreur envoi: {response.status_code}")
                
        except Exception as e:
            logger.error(f"[DISCORD] Exception lors de l'envoi: {e}")

    def notify_buy(self, symbol: str, price: float, quantity: float, amount: float, stop_loss=None, take_profit=None):
        # Merci l'ia pour le jolie Embed
        embed = DiscordEmbed(
            title="🟢 ACHAT — Simulation",
            color="00b300"
        )
        embed.add_embed_field(name="Action", value=symbol, inline=True)
        embed.add_embed_field(name="Prix d'achat", value=f"${price:.2f}", inline=True)
        embed.add_embed_field(name="Quantité", value=f"{quantity:.4f}", inline=True)
        embed.add_embed_field(name="Montant investi", value=f"${amount:.2f}", inline=True)
        
        if stop_loss:
            embed.add_embed_field(name="Stop Loss", value=f"${stop_loss:.2f}", inline=True)
        if take_profit:
            embed.add_embed_field(name="Take Profit", value=f"${take_profit:.2f}", inline=True)

        embed.set_footer(text=f"🤖 Trading Bot Simulation • {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        logger.info(f"[DISCORD] Notification BUY envoyée pour {symbol}")
        self._send(embed)

    def notify_sell(self, symbol: str, price: float, pnl: float, pnl_percent: float, reason: str):
        # Merci l'ia pour le jolie Embed
        is_profit = pnl >= 0
        color = "00b300" if is_profit else "ff0000"
        emoji = "📈" if is_profit else "📉"

        embed = DiscordEmbed(
            title=f"🔴 VENTE — Simulation {emoji}",
            color=color
        )
        embed.add_embed_field(name="Action", value=symbol, inline=True)
        embed.add_embed_field(name="Prix de vente", value=f"${price:.2f}", inline=True)
        embed.add_embed_field(name="Raison", value=reason, inline=True)
        embed.add_embed_field(
            name="PnL",
            value=f"${pnl:+.2f} ({pnl_percent:+.2f}%)",
            inline=True
        )

        embed.set_footer(text=f"🤖 Trading Bot Simulation • {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        logger.info(f"[DISCORD] Notification SELL envoyée pour {symbol}")
        self._send(embed)

    def notify_portfolio_summary(self, summary: dict, positions: dict):
        # Merci l'ia pour le jolie Embed
        pnl = summary["total_pnl"]
        pnl_pct = summary["total_pnl_percent"]
        color = "00b300" if pnl >= 0 else "ff0000"

        embed = DiscordEmbed(
            title="📊 Résumé du Portefeuille — Simulation",
            color=color
        )
        embed.add_embed_field(name="💵 Cash disponible", value=f"${summary['cash_balance']:.2f}", inline=True)
        embed.add_embed_field(name="📦 Total investi", value=f"${summary['total_invested']:.2f}", inline=True)
        embed.add_embed_field(name="💼 Valeur totale", value=f"${summary['portfolio_value']:.2f}", inline=True)
        embed.add_embed_field(
            name="📈 PnL Total",
            value=f"${pnl:+.2f} ({pnl_pct:+.2f}%)",
            inline=True
        )
        embed.add_embed_field(name="📂 Positions ouvertes", value=str(summary["open_positions"]), inline=True)
        embed.add_embed_field(name="🔄 Trades effectués", value=str(summary["total_trades"]), inline=True)

        embed.set_footer(text=f"🤖 Trading Bot Simulation • {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._send(embed)

    def notify_error(self, error_message: str):
        embed = DiscordEmbed(
            title="⚠️ Erreur - Trading Bot",
            description=error_message,
            color="ff9900"
        )
        embed.set_footer(text=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        self._send(embed)

    def notify_bot_start(self, initial_balance: float, watchlist: list):
        embed = DiscordEmbed(
            title="🚀 Bot de Trading Demarre | Mode Simulation",
            color="0099ff"
        )
        embed.add_embed_field(name="💰 Capital initial", value=f"${initial_balance:.2f}", inline=True)
        embed.add_embed_field(name="👀 Actions surveillees", value=", ".join(watchlist), inline=False)
        embed.set_footer(text=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        self._send(embed)

