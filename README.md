# DERIV AI PRO — market connection repair

Replace the repository's `app.py`, `requirements.txt`, and `README.md` with these files, then redeploy Streamlit using `app.py`.

This build uses Deriv's current public Options WebSocket endpoint:
`wss://api.derivws.com/trading/v1/options/ws/public`

Includes active markets, historical ticks, digit frequencies and basic Over/Under/Matches/Differs/Even/Odd backtesting. Market selection uses an integer index to avoid the previous list.index error.

Trading is intentionally disabled in this repair build. Current authenticated trading requires a REST Bearer-token request to obtain a short-lived account-specific OTP WebSocket URL. Do not use the old legacy authorize flow for live trading. Never commit API tokens to GitHub.
