// GENERATED from docs/openapi.json by scripts/api-types.mjs. Do not edit: run `npm run api:generate`.

export interface paths {
    "/api/v1/account": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Account */
        get: operations["get_account_api_v1_account_get"];
        /**
         * Set Account
         * @description Switch between demo and real. Refused while a chain or trade is running. REAL also needs the
         *     owner's permission (`PUT /account/real-trading`, decision D-15) and the owner's password again:
         *     this is the one request that makes trades use real money.
         */
        put: operations["set_account_api_v1_account_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/account/real-trading": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set Real Trading
         * @description Allow, or stop allowing, the switch to the REAL account. Needs the owner's password. It is
         *     written to the risk log. Taking it back is refused while REAL is the account in use.
         */
        put: operations["set_real_trading_api_v1_account_real_trading_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/account/telegram": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Telegram
         * @description Whether the bot is on and whether this person is connected to it.
         */
        get: operations["get_telegram_api_v1_account_telegram_get"];
        put?: never;
        post?: never;
        /**
         * Disconnect Telegram
         * @description Stop the bot writing to this person. The next password link goes to the admin instead.
         */
        delete: operations["disconnect_telegram_api_v1_account_telegram_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/account/telegram/connect": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Connect Telegram
         * @description A code to open the bot with: press Start there and this account is connected. It works once,
         *     for 15 minutes; asking again cancels the earlier one. 503 while the bot is off.
         */
        post: operations["connect_telegram_api_v1_account_telegram_connect_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/forgot": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Forgot Password
         * @description "Forgot password?": the admin is told and sends a reset link. The answer is the same whether
         *     or not the username exists, and at most five requests come from one address in 15 minutes.
         */
        post: operations["forgot_password_api_v1_auth_forgot_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/invitation/accept": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Accept Invitation
         * @description Make the account the invitation offers and log this browser in as it. The link is used up.
         *     409 `username_taken`, 422 `invalid_account`, 404 `link_invalid`.
         */
        post: operations["accept_invitation_api_v1_auth_invitation_accept_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/invitation/check": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Check Invitation
         * @description What an invitation is for, if it can still be used. 404 `link_invalid` for every other case
         *     (never existed, used, expired, cancelled): the same words, so guessing teaches nothing.
         */
        post: operations["check_invitation_api_v1_auth_invitation_check_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Login */
        post: operations["login_api_v1_auth_login_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Logout
         * @description End this browser's session. Fine to call when not logged in.
         */
        post: operations["logout_api_v1_auth_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/password": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Change Password
         * @description Change the password. Every other logged-in browser is logged out.
         */
        post: operations["change_password_api_v1_auth_password_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/profile": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set Profile
         * @description The person's own Telegram @name, so the admin knows where to send a link. Empty clears it.
         */
        put: operations["set_profile_api_v1_auth_profile_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/reset/check": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Check Reset
         * @description Whose password a reset link sets, if it can still be used (404 `link_invalid` otherwise).
         */
        post: operations["check_reset_api_v1_auth_reset_check_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/reset/use": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Use Reset
         * @description Set the new password, end every other session of that person and log this browser in.
         */
        post: operations["use_reset_api_v1_auth_reset_use_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/setup": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Setup
         * @description Create the owner account (once). The setup code is printed in the application's log.
         */
        post: operations["setup_api_v1_auth_setup_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/state": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get State
         * @description Is an owner account still to be created, and is this browser logged in?
         */
        get: operations["get_state_api_v1_auth_state_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/backtests": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Backtests
         * @description The latest backtests, newest first (without their results).
         */
        get: operations["list_backtests_api_v1_backtests_get"];
        put?: never;
        /**
         * Start Backtest
         * @description Replay the setup on the stored prices, every strategy on the same prices, in the
         *     background. 422 `invalid_backtest` (no window on those days, no prices stored), 409
         *     `backtest_running`.
         */
        post: operations["start_backtest_api_v1_backtests_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/backtests/{backtest_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Backtest
         * @description One backtest: its setup and, once done, the figures of each strategy.
         */
        get: operations["get_backtest_api_v1_backtests__backtest_id__get"];
        put?: never;
        post?: never;
        /** Delete Backtest */
        delete: operations["delete_backtest_api_v1_backtests__backtest_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/backtests/{backtest_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Cancel Backtest
         * @description Stop a running backtest (nothing of it is kept but the setup).
         */
        post: operations["cancel_backtest_api_v1_backtests__backtest_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/backtests/{backtest_id}/chains": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Chains
         * @description The chains of a backtest in time order, with every trade (filter by run: the index into
         *     `summary.strategies`, and by `status`: `completed`, `exhausted`, `failed`).
         */
        get: operations["list_chains_api_v1_backtests__backtest_id__chains_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/backtests/{backtest_id}/pairs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Pairs
         * @description Where a run opened its pairs, oldest first, with what each pair made: for the Market
         *     page's chart.
         */
        get: operations["list_pairs_api_v1_backtests__backtest_id__pairs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/backtests/{backtest_id}/replay": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Replay Stretch
         * @description A stretch (at most 24 hours and 1,500 candles) of a finished backtest's run, for the
         *     Replay page: the candles, what the detector found, when pairs could open and every chain that
         *     started in it with its trades. 422 `invalid_backtest` for an unfinished backtest or a stretch
         *     that is too long.
         */
        get: operations["replay_stretch_api_v1_backtests__backtest_id__replay_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bot": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Bot
         * @description Whether the bot is off, running, or has a problem. Never the token.
         */
        get: operations["get_bot_api_v1_bot_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bot/token": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Put Bot Token
         * @description Check the token with Telegram, store it encrypted (needs SECRET_KEY) and start the bot.
         *     422 if it is not a token or Telegram refuses it, 503 if Telegram cannot be reached.
         */
        put: operations["put_bot_token_api_v1_bot_token_put"];
        post?: never;
        /**
         * Delete Bot Token
         * @description Turn the bot off and forget its token. Fine if there was none.
         */
        delete: operations["delete_bot_token_api_v1_bot_token_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/brokers": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Brokers
         * @description Each broker: switched on or off, and where its connection is.
         */
        get: operations["list_brokers_api_v1_brokers_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/brokers/{broker}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set Broker
         * @description Switch a broker off (its connection closes and its login attempts stop) or on (it connects
         *     at once). Remembered across restarts. Switching off is refused (409 `broker_switch_refused`)
         *     while it has open trades, running chains or a running session.
         */
        put: operations["set_broker_api_v1_brokers__broker__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chains": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Chains
         * @description Newest first. The database trails the engine by a moment; the WebSocket snapshot is the
         *     live picture of what is running right now.
         */
        get: operations["list_chains_api_v1_chains_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chains/{chain_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Chain */
        get: operations["get_chain_api_v1_chains__chain_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chains/{chain_id}/end": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * End Chain
         * @description End the chain at once, so the group is free for new signals (the dashboard's "skip to
         *     base"). An open trade still settles and is recorded, but nothing follows it.
         */
        post: operations["end_chain_api_v1_chains__chain_id__end_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chains/{chain_id}/stop-after-current": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop After Current
         * @description Let the open trade settle, then end the chain without a further step. Repeating it is
         *     harmless.
         */
        post: operations["stop_after_current_api_v1_chains__chain_id__stop_after_current_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/deriv/assets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Assets
         * @description Every asset Deriv lists, with the Rise/Fall trade lengths it allows, as the running engine
         *     knows them. Empty, with the reason, while the engine is not connected to Deriv.
         */
        get: operations["assets_api_v1_deriv_assets_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/deriv/check": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Check
         * @description Which Deriv account the stored demo (or real) token opens. Reads Deriv's account list
         *     only: nothing is traded, and the engine does not need to be stopped.
         */
        post: operations["check_api_v1_deriv_check_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/engine": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Engine State
         * @description Whether the engine is running, why it is not, and which logins it has.
         */
        get: operations["get_engine_state_api_v1_engine_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/engine/restart": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restart Engine
         * @description Stop and start again, for example after changing a stored login.
         */
        post: operations["restart_engine_api_v1_engine_restart_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/engine/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start Engine
         * @description Start the engine on the DEMO account: it connects to Quotex and Telegram and begins taking
         *     signals. Does nothing if it is running. 409 `engine_start_failed` says why it could not.
         */
        post: operations["start_engine_api_v1_engine_start_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/engine/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop Engine
         * @description Stop the engine. Trades that are open stay open on Quotex and run to their expiry; here they
         *     are marked `unknown` straight away (the application can no longer follow them).
         */
        post: operations["stop_engine_api_v1_engine_stop_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/groups": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Groups */
        get: operations["list_groups_api_v1_groups_get"];
        put?: never;
        /** Create Group */
        post: operations["create_group_api_v1_groups_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/groups/{group_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Group */
        get: operations["get_group_api_v1_groups__group_id__get"];
        /**
         * Update Group
         * @description Chains already running keep the settings they started with.
         */
        put: operations["update_group_api_v1_groups__group_id__put"];
        post?: never;
        /**
         * Delete Group
         * @description Only a group with no history can be deleted; otherwise disable it.
         */
        delete: operations["delete_group_api_v1_groups__group_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/groups/{group_id}/pause": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Pause Group
         * @description New signals of the group are ignored (and say so); its running chains finish.
         */
        post: operations["pause_group_api_v1_groups__group_id__pause_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/groups/{group_id}/resume": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Resume Group */
        post: operations["resume_group_api_v1_groups__group_id__resume_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/groups/{group_id}/risk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Group Risk */
        get: operations["get_group_risk_api_v1_groups__group_id__risk_get"];
        /**
         * Set Group Risk
         * @description Works with or without the engine running, so limits can be set before it is enabled.
         */
        put: operations["set_group_risk_api_v1_groups__group_id__risk_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health
         * @description Liveness check. Contains no secrets.
         */
        get: operations["health_api_v1_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List History
         * @description Newest start first. A row holds one chain, or the chains opened to run together (a
         *     session's pair, a flip group's opposite pair).
         */
        get: operations["list_history_api_v1_history_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/invitations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Invite
         * @description A one-time invitation, to send by hand. Shown once: only a hash is kept. With the Telegram
         *     bot working it comes with a second address that opens the bot (`telegram_url`); either one
         *     uses the invitation up.
         */
        post: operations["invite_api_v1_invitations_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/kill-switch": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Engage Kill Switch
         * @description No order goes out from now on, follow-ups included. Repeating it is harmless.
         */
        post: operations["engage_kill_switch_api_v1_kill_switch_post"];
        /** Release Kill Switch */
        delete: operations["release_kill_switch_api_v1_kill_switch_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/links": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Links
         * @description The newest invitations (or reset links) with their state: pending, used, expired or
         *     cancelled. The secrets are not here: they are shown once, when the link is made.
         */
        get: operations["list_links_api_v1_links_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/links/{link_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Cancel Link
         * @description Cancel a link that has not been used yet. 409 if it was used, expired or cancelled.
         */
        post: operations["cancel_link_api_v1_links__link_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/market/candles": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Candles
         * @description The candles of an asset's stored prices, at most 5,000 per request (422
         *     `invalid_market` beyond). A period without stored prices simply has no candles.
         */
        get: operations["candles_api_v1_market_candles_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/market/patterns": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Patterns
         * @description The consolidation patterns, each with its default settings.
         */
        get: operations["patterns_api_v1_market_patterns_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/market/scan": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Scan
         * @description Every consolidation, breakout and trend in a period (at most 31 days), with the
         *     statistics. 422 `invalid_market` without stored prices or with settings that do not fit.
         */
        post: operations["scan_api_v1_market_scan_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/patterns": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Patterns */
        get: operations["list_patterns_api_v1_patterns_get"];
        put?: never;
        /** Create Pattern */
        post: operations["create_pattern_api_v1_patterns_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/patterns/{pattern_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Update Pattern */
        put: operations["update_pattern_api_v1_patterns__pattern_id__put"];
        post?: never;
        /** Delete Pattern */
        delete: operations["delete_pattern_api_v1_patterns__pattern_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/prices": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Prices
         * @description The assets whose prices are stored, and the download running now, if any.
         */
        get: operations["list_prices_api_v1_prices_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/prices/assets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Asset Names
         * @description Every asset Deriv lists, with Deriv's own name ("Volatility 75 (1s) Index" for `1HZ75V`)
         *     and its family, from Deriv's public service (no login). Without Deriv: `available: false`
         *     with the reason, never an error.
         */
        get: operations["asset_names_api_v1_prices_assets_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/prices/downloads": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Downloads
         * @description The latest downloads, newest first.
         */
        get: operations["list_downloads_api_v1_prices_downloads_get"];
        put?: never;
        /**
         * Start Download
         * @description Download the prices of an asset for a period (at most 31 days), in the background. The
         *     parts already stored are skipped. 409 `download_running` while another one runs.
         */
        post: operations["start_download_api_v1_prices_downloads_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/prices/downloads/{download_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Cancel Download
         * @description Stop a running download; the prices it stored are kept.
         */
        post: operations["cancel_download_api_v1_prices_downloads__download_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/prices/{asset}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Forget Prices
         * @description Delete the stored prices of an asset.
         */
        delete: operations["forget_prices_api_v1_prices__asset__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quotex/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Login Status
         * @description Where the Quotex login is: logged out, talking to Quotex, waiting for the PIN, or logged in.
         *     Safe after a page reload.
         */
        get: operations["login_status_api_v1_quotex_login_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quotex/login/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Cancel
         * @description Drop a login that is in progress.
         */
        post: operations["login_cancel_api_v1_quotex_login_cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quotex/login/pin": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Pin
         * @description The PIN Quotex e-mailed. The login carries on and the answer says how it ended.
         */
        post: operations["login_pin_api_v1_quotex_login_pin_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quotex/login/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Start
         * @description Log in with the stored email and password. If Quotex e-mails a PIN, the answer says
         *     `pin_needed`. Needs the engine stopped. A refused login is not an error here: it comes back as
         *     `logged_out` with the reason in `message`.
         */
        post: operations["login_start_api_v1_quotex_login_start_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quotex/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Logout
         * @description Forget the stored Quotex login (the engine then logs in with the password). Needs the
         *     engine stopped.
         */
        post: operations["logout_api_v1_quotex_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/reports/breakdown": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Breakdown
         * @description The same figures split by group, trading session, asset, strategy, hour of day or weekday.
         */
        get: operations["get_breakdown_api_v1_reports_breakdown_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/reports/depth": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Depth
         * @description How far chains go: how often each step is reached, and what it costs.
         */
        get: operations["get_depth_api_v1_reports_depth_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/reports/equity": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Equity
         * @description The result of each day with trades and the running total, for the profit curve.
         */
        get: operations["get_equity_api_v1_reports_equity_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/reports/export/breakdown.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Export Breakdown Csv
         * @description A breakdown as a CSV file.
         */
        get: operations["export_breakdown_csv_api_v1_reports_export_breakdown_csv_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/reports/export/trades.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Export Trades Csv
         * @description Every trade in the range, whatever its status (the range here is when it was created), as a
         *     UTF-8 CSV with a byte-order mark. Streamed, so a long history does not sit in memory.
         */
        get: operations["export_trades_csv_api_v1_reports_export_trades_csv_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/reports/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Summary
         * @description Profit, win rate, drawdown, streaks and how the win rate compares with break-even.
         */
        get: operations["get_summary_api_v1_reports_summary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/risk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Risk */
        get: operations["get_risk_api_v1_risk_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/risk/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Risk Events
         * @description Every order a limit blocked and every other safety event, newest first.
         */
        get: operations["list_risk_events_api_v1_risk_events_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/risk/limits": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set Risk Limits
         * @description Set the global limits. Works with or without the engine running, so they can be set before
         *     it is ever enabled. Today's result is kept: this is no way to reset a stop-loss.
         */
        put: operations["set_risk_limits_api_v1_risk_limits_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/secrets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Secrets
         * @description Which secrets are stored, and whether SECRET_KEY can read them. Never a value.
         */
        get: operations["get_secrets_api_v1_secrets_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/secrets/{name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Put Secret
         * @description Store a secret, encrypted, replacing the earlier one. Needs SECRET_KEY in `backend/.env`.
         */
        put: operations["put_secret_api_v1_secrets__name__put"];
        post?: never;
        /**
         * Delete Secret
         * @description Remove a stored secret. Fine if it was not set.
         */
        delete: operations["delete_secret_api_v1_secrets__name__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sessions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Sessions */
        get: operations["list_sessions_api_v1_sessions_get"];
        put?: never;
        /**
         * Create Session
         * @description Saves the session. Its window may overlap another's: sessions run side by side.
         */
        post: operations["create_session_api_v1_sessions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sessions/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Runs
         * @description Runs of every session (or of one), newest first, each with what was simulated beside it.
         */
        get: operations["list_runs_api_v1_sessions_runs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sessions/simulations/{simulation_id}/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Simulation History
         * @description The pairs a simulation opened, newest first, each with its two sides and the trades it
         *     would have placed on each. None of them was sent.
         */
        get: operations["list_simulation_history_api_v1_sessions_simulations__simulation_id__history_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sessions/{session_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Session */
        get: operations["get_session_api_v1_sessions__session_id__get"];
        /**
         * Update Session
         * @description Refused while the session is running. Saving a 'once' session arms it again.
         */
        put: operations["update_session_api_v1_sessions__session_id__put"];
        post?: never;
        /**
         * Delete Session
         * @description Only a session with no runs on record can be deleted; otherwise disable it.
         */
        delete: operations["delete_session_api_v1_sessions__session_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sessions/{session_id}/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start Session Now
         * @description Begin a run now, for a window of the session's usual length; the first pair goes out at
         *     once. Refused while this session has a run in progress; other sessions may be running.
         */
        post: operations["start_session_now_api_v1_sessions__session_id__start_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sessions/{session_id}/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop Session
         * @description No new pairs from now on; the chains already running finish. The session's simulations
         *     stop too, also when only they are still going (the answer is then the ended run).
         */
        post: operations["stop_session_api_v1_sessions__session_id__stop_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/settings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Settings
         * @description The settings that can be changed here, with where each value comes from.
         */
        get: operations["get_settings_api_v1_settings_get"];
        /**
         * Put Settings
         * @description Save some settings (all or none: a bad value changes nothing). `null` clears a stored one.
         */
        put: operations["put_settings_api_v1_settings_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/settings/env-logins": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Env Logins
         * @description Which logins are still written in `backend/.env`, and which of those are already stored.
         *     Never a value.
         */
        get: operations["get_env_logins_api_v1_settings_env_logins_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/settings/env-logins/import": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Import Env Logins
         * @description Move the logins from `backend/.env` into the encrypted store (never over one that is already
         *     stored). `.env` itself is not touched: delete those lines yourself, or use `npm run env:import`.
         *     Needs SECRET_KEY.
         */
        post: operations["import_env_logins_api_v1_settings_env_logins_import_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/signals": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Signals
         * @description Every message the groups sent, newest first, with what became of it and why.
         */
        get: operations["list_signals_api_v1_signals_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/signals/{signal_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Signal */
        get: operations["get_signal_api_v1_signals__signal_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Status
         * @description The whole picture of the system now: the same data the WebSocket sends first.
         */
        get: operations["get_status_api_v1_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/chats": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Chats
         * @description Groups and channels the logged-in Telegram account is in, by name, marking the ones that
         *     already have a group here. Needs the engine running (it owns the Telegram connection) and
         *     Telegram connected. Private chats are left out: signals come from groups and channels.
         */
        get: operations["list_chats_api_v1_telegram_chats_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Login Status
         * @description Where the Telegram login is: logged out, waiting for the code, waiting for the two-step
         *     password, or logged in. Safe to call after a page reload: a half-made login is still here.
         */
        get: operations["login_status_api_v1_telegram_login_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/login/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Cancel
         * @description Drop a login that is half made.
         */
        post: operations["login_cancel_api_v1_telegram_login_cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/login/code": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Code
         * @description Step 2: the code. The answer says if a password is needed next, or the login is done.
         */
        post: operations["login_code_api_v1_telegram_login_code_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/login/password": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Password
         * @description Step 3, only for an account with two-step verification.
         */
        post: operations["login_password_api_v1_telegram_login_password_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/login/resend": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Resend
         * @description Ask Telegram to send the same code another way (SMS, a call).
         */
        post: operations["login_resend_api_v1_telegram_login_resend_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/login/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login Start
         * @description Step 1: Telegram sends a code to this number. Needs the API id and hash stored first, and
         *     the engine stopped.
         */
        post: operations["login_start_api_v1_telegram_login_start_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/telegram/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Logout
         * @description Forget the Telegram login (and end it on Telegram's side if it can be reached). Needs the
         *     engine stopped.
         */
        post: operations["logout_api_v1_telegram_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/trades": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Trades
         * @description Newest first.
         */
        get: operations["list_trades_api_v1_trades_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/trades/{trade_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Trade */
        get: operations["get_trade_api_v1_trades__trade_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List People
         * @description Every account and its status, and the "Forgot password?" requests waiting for a link.
         */
        get: operations["list_people_api_v1_users_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/requests/{request_id}/dismiss": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Dismiss Request
         * @description Forget a "Forgot password?" request without sending anything.
         */
        post: operations["dismiss_request_api_v1_users_requests__request_id__dismiss_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}/deactivate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Deactivate
         * @description Sign the person out at once (every browser and live feed), stop their engine (what is open at
         *     the broker settles there) and refuse their login. Their data stays. 409 for the admin.
         */
        post: operations["deactivate_api_v1_users__user_id__deactivate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}/reactivate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Reactivate
         * @description Let the person log in again. Their engine stays off until they start it.
         */
        post: operations["reactivate_api_v1_users__user_id__reactivate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}/reset-link": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Make Reset Link
         * @description A one-time link for a new password, to send to the person (it also answers their "Forgot
         *     password?"). Shown once. 409 for the admin: their password is changed on the machine.
         */
        post: operations["make_reset_link_api_v1_users__user_id__reset_link_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}/reset-link/send": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send Reset Link
         * @description "Send by Telegram": make a reset link and have the bot send it to the person's chat. The
         *     link is not shown to the admin. If it could not be sent (the person blocked the bot, the bot is
         *     off) nothing is left over and the answer says why: copy a link instead.
         */
        post: operations["send_reset_link_api_v1_users__user_id__reset_link_send_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/{user_id}/sign-out": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Sign Out
         * @description Log the person out everywhere (they log in again).
         */
        post: operations["sign_out_api_v1_users__user_id__sign_out_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** AcceptIn */
        AcceptIn: {
            /** Password */
            password: string;
            /**
             * Secret
             * @description The secret of a link.
             */
            secret: string;
            /** Username */
            username: string;
        };
        /** AccountChangedMessage */
        AccountChangedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["AccountEventOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "account.changed";
        };
        /** AccountEventOut */
        AccountEventOut: {
            account_type: components["schemas"]["AccountType"];
        };
        /** AccountIn */
        AccountIn: {
            account_type: components["schemas"]["AccountType"];
            /**
             * Password
             * @description The owner's password: required to switch to REAL, not to go back to demo.
             */
            password?: string | null;
        };
        /** AccountOut */
        AccountOut: {
            account_type: components["schemas"]["AccountType"];
            /** Real Trading Allowed */
            real_trading_allowed: boolean;
        };
        /**
         * AccountType
         * @enum {string}
         */
        AccountType: "demo" | "real";
        /** AssetNameOut */
        AssetNameOut: {
            /**
             * Asset
             * @description The code: `1HZ75V`, `R_75`, `EURUSD`.
             */
            asset: string;
            /**
             * Group
             * @description A family to sort by: `Volatility indices`, `Forex` ...
             */
            group: string;
            /**
             * Name
             * @description Deriv's own name: `Volatility 75 (1s) Index`.
             */
            name: string;
        };
        /** AssetNamesOut */
        AssetNamesOut: {
            /** Available */
            available: boolean;
            /** Items */
            items: components["schemas"]["AssetNameOut"][];
            /**
             * Reason
             * @description Why there is no list, in words.
             */
            reason: string | null;
        };
        /**
         * AssetSuffixMode
         * @enum {string}
         */
        AssetSuffixMode: "otc" | "none" | "auto";
        /**
         * AuthStateOut
         * @description What the dashboard needs to decide which page to show first.
         */
        AuthStateOut: {
            /** Authenticated */
            authenticated: boolean;
            /** Setup Required */
            setup_required: boolean;
            user?: components["schemas"]["UserOut"] | null;
        };
        /** BacktestChainOut */
        BacktestChainOut: {
            /**
             * Day
             * Format: date
             */
            day: string;
            /** @description The leg: the first trade's direction. */
            origin: components["schemas"]["Direction"];
            /** Pair No */
            pair_no: number;
            /** Profit */
            profit: string;
            /** Seq */
            seq: number;
            /**
             * Started
             * Format: date-time
             */
            started: string;
            /** @description `completed` (won), `exhausted`, or `failed`. */
            status: components["schemas"]["ChainStatus"];
            /**
             * Steps
             * @description Trades in the chain.
             */
            steps: number;
            /**
             * Strategy
             * @description Index into the result's runs (`summary.strategies`).
             */
            strategy: number;
            /** Trades */
            trades: components["schemas"]["BacktestTradeOut"][];
        };
        /** BacktestChainsOut */
        BacktestChainsOut: {
            /** Items */
            items: components["schemas"]["BacktestChainOut"][];
            /** Total */
            total: number;
        };
        /** BacktestIn */
        "BacktestIn-Input": {
            /** Asset */
            asset: string;
            /** Base Stake */
            base_stake: number | string;
            /**
             * Check First Day
             * @description A second period, to judge settings chosen on the first.
             */
            check_first_day?: string | null;
            /** Check Last Day */
            check_last_day?: string | null;
            /**
             * Duration S
             * @description The trade (and candle) length.
             */
            duration_s: number;
            /**
             * End Time
             * Format: time
             * @description Before `start_time`: the window crosses midnight.
             */
            end_time: string;
            /**
             * First Day
             * Format: date
             * @description The first day replayed, in `timezone`.
             */
            first_day: string;
            /**
             * Last Day
             * Format: date
             * @description The last day replayed (included). At most 92 days.
             */
            last_day: string;
            /**
             * Loss Limit
             * @description Per window.
             */
            loss_limit?: number | string | null;
            /** @description `breakout`: what counts as a consolidation and a breakout. */
            market?: components["schemas"]["MarketRulesIn"];
            /**
             * Max Open Pairs
             * @default 1
             */
            max_open_pairs: number;
            /**
             * Max Pairs
             * @description Per window.
             */
            max_pairs?: number | null;
            /** @default sequential */
            mode: components["schemas"]["SessionMode"];
            /**
             * Name
             * @description Shown in the list; made up if empty.
             */
            name?: string | null;
            /**
             * Opens
             * @description When pairs open: `window` (all through it), `breakout` (only while a trend is on, after a breakout), or both, compared side by side.
             */
            opens?: components["schemas"]["OpenRule"][];
            /**
             * Order Delay S
             * @description From deciding a trade to its purchase.
             * @default 0.5
             */
            order_delay_s: number;
            /**
             * Pause S
             * @default 0
             */
            pause_s: number;
            /**
             * Payout Pct
             * @description Assumed: a win pays stake x this %. Deriv keeps no past payouts.
             * @default 88
             */
            payout_pct: number | string;
            /**
             * Profit Target
             * @description Per window.
             */
            profit_target?: number | string | null;
            /**
             * Start Time
             * Format: time
             * @description The session window, wall-clock in `timezone`.
             */
            start_time: string;
            /**
             * Step Delay S
             * @description From a trade's end to deciding the next step.
             * @default 1
             */
            step_delay_s: number;
            /** Strategies */
            strategies: components["schemas"]["BacktestStrategyIn-Input"][];
            /**
             * Timezone
             * @default UTC
             */
            timezone: string;
            /**
             * Trend Max Candles
             * @description `breakout`: stop opening pairs this many candles after the breakout, or earlier at the next consolidation; null: only at the next consolidation.
             * @default 20
             */
            trend_max_candles: number | null;
            /**
             * Weekdays
             * @description 0 = Monday ... 6 = Sunday.
             */
            weekdays?: number[];
        };
        /** BacktestIn */
        "BacktestIn-Output": {
            /** Asset */
            asset: string;
            /** Base Stake */
            base_stake: string;
            /**
             * Check First Day
             * @description A second period, to judge settings chosen on the first.
             */
            check_first_day?: string | null;
            /** Check Last Day */
            check_last_day?: string | null;
            /**
             * Duration S
             * @description The trade (and candle) length.
             */
            duration_s: number;
            /**
             * End Time
             * Format: time
             * @description Before `start_time`: the window crosses midnight.
             */
            end_time: string;
            /**
             * First Day
             * Format: date
             * @description The first day replayed, in `timezone`.
             */
            first_day: string;
            /**
             * Last Day
             * Format: date
             * @description The last day replayed (included). At most 92 days.
             */
            last_day: string;
            /**
             * Loss Limit
             * @description Per window.
             */
            loss_limit?: string | null;
            /** @description `breakout`: what counts as a consolidation and a breakout. */
            market?: components["schemas"]["MarketRulesIn"];
            /**
             * Max Open Pairs
             * @default 1
             */
            max_open_pairs: number;
            /**
             * Max Pairs
             * @description Per window.
             */
            max_pairs?: number | null;
            /** @default sequential */
            mode: components["schemas"]["SessionMode"];
            /**
             * Name
             * @description Shown in the list; made up if empty.
             */
            name?: string | null;
            /**
             * Opens
             * @description When pairs open: `window` (all through it), `breakout` (only while a trend is on, after a breakout), or both, compared side by side.
             */
            opens?: components["schemas"]["OpenRule"][];
            /**
             * Order Delay S
             * @description From deciding a trade to its purchase.
             * @default 0.5
             */
            order_delay_s: number;
            /**
             * Pause S
             * @default 0
             */
            pause_s: number;
            /**
             * Payout Pct
             * @description Assumed: a win pays stake x this %. Deriv keeps no past payouts.
             * @default 88
             */
            payout_pct: string;
            /**
             * Profit Target
             * @description Per window.
             */
            profit_target?: string | null;
            /**
             * Start Time
             * Format: time
             * @description The session window, wall-clock in `timezone`.
             */
            start_time: string;
            /**
             * Step Delay S
             * @description From a trade's end to deciding the next step.
             * @default 1
             */
            step_delay_s: number;
            /** Strategies */
            strategies: components["schemas"]["BacktestStrategyIn-Output"][];
            /**
             * Timezone
             * @default UTC
             */
            timezone: string;
            /**
             * Trend Max Candles
             * @description `breakout`: stop opening pairs this many candles after the breakout, or earlier at the next consolidation; null: only at the next consolidation.
             * @default 20
             */
            trend_max_candles: number | null;
            /**
             * Weekdays
             * @description 0 = Monday ... 6 = Sunday.
             */
            weekdays?: number[];
        };
        /** BacktestItemOut */
        BacktestItemOut: {
            /** Asset */
            asset: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Error */
            error: string | null;
            /** Finished At */
            finished_at: string | null;
            /**
             * First Day
             * Format: date
             */
            first_day: string;
            /** Id */
            id: number;
            /**
             * Last Day
             * Format: date
             */
            last_day: string;
            /** Name */
            name: string;
            /** Progress */
            progress: number;
            /**
             * State
             * @enum {string}
             */
            state: "running" | "done" | "failed" | "cancelled";
            /** Strategies */
            strategies: components["schemas"]["Strategy"][];
        };
        /** BacktestOut */
        BacktestOut: {
            /** Asset */
            asset: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Error */
            error: string | null;
            /** Finished At */
            finished_at: string | null;
            /**
             * First Day
             * Format: date
             */
            first_day: string;
            /** Id */
            id: number;
            /**
             * Last Day
             * Format: date
             */
            last_day: string;
            /** Name */
            name: string;
            /** Progress */
            progress: number;
            setup: components["schemas"]["BacktestIn-Output"];
            /**
             * State
             * @enum {string}
             */
            state: "running" | "done" | "failed" | "cancelled";
            /** Strategies */
            strategies: components["schemas"]["Strategy"][];
            summary: components["schemas"]["BacktestSummaryOut"] | null;
        };
        /** BacktestPairOut */
        BacktestPairOut: {
            /**
             * At
             * Format: date-time
             * @description When the pair's first trades started.
             */
            at: string;
            /**
             * Lost
             * @description A leg lost every step.
             */
            lost: boolean;
            /**
             * Profit
             * @description Both legs together.
             */
            profit: string;
        };
        /** BacktestPairsOut */
        BacktestPairsOut: {
            /**
             * Items
             * @description Oldest first.
             */
            items: components["schemas"]["BacktestPairOut"][];
            /**
             * Total
             * @description All the run's pairs; `items` stops at 20,000.
             */
            total: number;
        };
        /**
         * BacktestReplayOut
         * @description A stretch of one run, for the Replay page.
         */
        BacktestReplayOut: {
            /** Asset */
            asset: string;
            /**
             * Candles
             * @description Oldest first, from `start` to `end`.
             */
            candles: components["schemas"]["CandleOut"][];
            /**
             * Chains
             * @description Those that started in the stretch.
             */
            chains: components["schemas"]["BacktestChainOut"][];
            /**
             * Chains Total
             * @description All of them; `chains` stops at 4,000.
             */
            chains_total: number;
            /**
             * Consolidations
             * @description Those touching the stretch.
             */
            consolidations: components["schemas"]["ConsolidationOut"][];
            /**
             * End
             * Format: date-time
             */
            end: string;
            /**
             * Length
             * @description Seconds per candle (the trade length).
             */
            length: number;
            /** Max Open Pairs */
            max_open_pairs: number;
            mode: components["schemas"]["SessionMode"];
            /**
             * On
             * @description When the run could open pairs: after a breakout until the next consolidation or the candle limit, or the session windows for an always-on run.
             */
            on: components["schemas"]["SpanOut"][];
            /** @description How the run opened pairs: `window` or `breakout`. */
            opens: components["schemas"]["OpenRule"];
            rules: components["schemas"]["MarketRulesIn"];
            /** Run */
            run: number;
            /**
             * Skipped
             * @description Rounds inside `on` in which no pair opened (a pair at every candle only).
             */
            skipped: components["schemas"]["SkipOut"][];
            /**
             * Start
             * Format: date-time
             */
            start: string;
            /** Trend Max Candles */
            trend_max_candles: number | null;
            /**
             * Trends
             * @description Those touching the stretch.
             */
            trends: components["schemas"]["TrendOut"][];
        };
        /**
         * BacktestStrategyIn
         * @description One strategy to compare: the same rules as a session's (steps and multipliers).
         */
        "BacktestStrategyIn-Input": {
            /**
             * Custom Pattern
             * @description `custom` only: one entry per trade; true means the opposite of the first.
             */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /** Multipliers */
            multipliers?: (number | string)[];
            strategy: components["schemas"]["Strategy"];
        };
        /**
         * BacktestStrategyIn
         * @description One strategy to compare: the same rules as a session's (steps and multipliers).
         */
        "BacktestStrategyIn-Output": {
            /**
             * Custom Pattern
             * @description `custom` only: one entry per trade; true means the opposite of the first.
             */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /** Multipliers */
            multipliers?: string[];
            strategy: components["schemas"]["Strategy"];
        };
        /** BacktestSummaryOut */
        BacktestSummaryOut: {
            /**
             * Seconds
             * @description How long the replay took.
             */
            seconds: number;
            /** Strategies */
            strategies: components["schemas"]["StrategyResultOut"][];
            /** Windows */
            windows: number;
        };
        /** BacktestTradeOut */
        BacktestTradeOut: {
            direction: components["schemas"]["Direction"];
            /**
             * End
             * Format: date-time
             */
            end: string;
            /** Entry */
            entry: number;
            /** Exit */
            exit: number;
            /** Profit */
            profit: string;
            /** Stake */
            stake: string;
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /** BacktestsOut */
        BacktestsOut: {
            /** Items */
            items: components["schemas"]["BacktestItemOut"][];
        };
        /** BalanceOut */
        BalanceOut: {
            account_type: components["schemas"]["AccountType"];
            /** Balance */
            balance: string;
            broker: components["schemas"]["Broker"];
            /**
             * Taken At
             * Format: date-time
             */
            taken_at: string;
        };
        /** BalanceUpdatedMessage */
        BalanceUpdatedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["BalanceOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "balance.updated";
        };
        /**
         * BotOut
         * @description The bot as the admin sees it. The token is never in an answer.
         */
        BotOut: {
            /**
             * Error
             * @description The last problem, in plain words.
             */
            error: string | null;
            /**
             * State
             * @enum {string}
             */
            state: "off" | "starting" | "running" | "error";
            /** Token Set */
            token_set: boolean;
            /**
             * Username
             * @description The bot's @name, once Telegram has said.
             */
            username: string | null;
        };
        /** BotTokenIn */
        BotTokenIn: {
            /**
             * Token
             * @description From @BotFather.
             */
            token: string;
        };
        /**
         * BreakBy
         * @enum {string}
         */
        BreakBy: "close" | "touch";
        /**
         * BreakdownKind
         * @enum {string}
         */
        BreakdownKind: "group" | "session" | "broker" | "asset" | "strategy" | "hour" | "weekday";
        /** BreakdownOut */
        BreakdownOut: {
            by: components["schemas"]["BreakdownKind"];
            filter: components["schemas"]["FilterOut"];
            /** Rows */
            rows: components["schemas"]["BreakdownRowOut"][];
        };
        /** BreakdownRowOut */
        BreakdownRowOut: {
            /** Key */
            key: string;
            /** Label */
            label: string;
            metrics: components["schemas"]["MetricsOut"];
        };
        /** BreakoutOut */
        BreakoutOut: {
            /** Close */
            close: number;
            /**
             * Direction
             * @enum {string}
             */
            direction: "up" | "down";
            /**
             * Known
             * Format: date-time
             * @description When the breakout was known: the last one's end.
             */
            known: string;
            /**
             * Level
             * @description The range's high (up) or low (down) that was broken.
             */
            level: number;
            /**
             * Start
             * Format: date-time
             * @description The first breakout candle.
             */
            start: string;
        };
        /**
         * Broker
         * @description Where a trade is placed (decision D-75). Groups and sessions choose one from Phase 20.
         * @enum {string}
         */
        Broker: "quotex" | "deriv";
        /** BrokerNeedOut */
        BrokerNeedOut: {
            /**
             * Broker
             * @enum {string}
             */
            broker: "Deriv" | "Quotex";
            /** Missing */
            missing: string[];
        };
        /** BrokerOut */
        BrokerOut: {
            broker: components["schemas"]["Broker"];
            /** Detail */
            detail?: string | null;
            /**
             * Enabled
             * @description False: the owner switched it off (remembered).
             */
            enabled: boolean;
            /**
             * State
             * @enum {string}
             */
            state: "off" | "needs_you" | "connected" | "connecting" | "reconnecting" | "disconnected" | "no_login" | "engine_stopped";
        };
        /** BrokerSwitchIn */
        BrokerSwitchIn: {
            /** Enabled */
            enabled: boolean;
        };
        /** BrokersOut */
        BrokersOut: {
            /** Items */
            items: components["schemas"]["BrokerOut"][];
        };
        /** CandleOut */
        CandleOut: {
            /** Close */
            close: number;
            /** High */
            high: number;
            /** Low */
            low: number;
            /** Open */
            open: number;
            /**
             * Start
             * Format: date-time
             */
            start: string;
            /**
             * Ticks
             * @description Prices inside the candle.
             */
            ticks: number;
        };
        /** CandlesOut */
        CandlesOut: {
            /** Asset */
            asset: string;
            /**
             * End
             * Format: date-time
             */
            end: string;
            /**
             * Items
             * @description Oldest first; a period without prices has none.
             */
            items: components["schemas"]["CandleOut"][];
            /**
             * Length
             * @description Seconds per candle.
             */
            length: number;
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /** ChainAdvancedMessage */
        ChainAdvancedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["ChainOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "chain.advanced";
        };
        /** ChainControlOut */
        ChainControlOut: {
            chain: components["schemas"]["ChainOut"];
            /** Stop Requested */
            stop_requested: boolean;
        };
        /** ChainDetailOut */
        ChainDetailOut: {
            chain: components["schemas"]["ChainOut"];
            signal: components["schemas"]["SignalOut"] | null;
            /** Trades */
            trades: components["schemas"]["TradeOut"][];
        };
        /** ChainEndedMessage */
        ChainEndedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["ChainOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "chain.ended";
        };
        /** ChainOut */
        ChainOut: {
            account_type: components["schemas"]["AccountType"];
            /** Asset */
            asset: string;
            /** Base Stake */
            base_stake: string;
            broker: components["schemas"]["Broker"];
            /** Consecutive Losses */
            consecutive_losses: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Duration S */
            duration_s: number;
            /** End Reason */
            end_reason: string | null;
            /** Ended At */
            ended_at: string | null;
            /** Group Id */
            group_id: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Max Steps */
            max_steps: number;
            /** Multipliers */
            multipliers: string[];
            origin_direction: components["schemas"]["Direction"];
            /** Pair No */
            pair_no: number | null;
            /** Session Run Id */
            session_run_id: string | null;
            /** Signal Id */
            signal_id: string | null;
            status: components["schemas"]["ChainStatus"];
            /** Step */
            step: number;
            strategy: components["schemas"]["Strategy"];
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** ChainStartedMessage */
        ChainStartedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["ChainOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "chain.started";
        };
        /**
         * ChainStatus
         * @enum {string}
         */
        ChainStatus: "pending" | "open" | "completed" | "exhausted" | "stopped" | "failed" | "unknown";
        /** ChatOut */
        ChatOut: {
            /**
             * Added
             * @description A group for this chat already exists.
             */
            added: boolean;
            /**
             * Chat Id
             * @description What a group's `telegram_chat_id` must be.
             */
            chat_id: number;
            /**
             * Kind
             * @enum {string}
             */
            kind: "group" | "channel";
            /** Title */
            title: string;
        };
        /** ChatsOut */
        ChatsOut: {
            /** Items */
            items: components["schemas"]["ChatOut"][];
        };
        /**
         * ClientMessage
         * @description The only message a client may send on /ws.
         */
        ClientMessage: components["schemas"]["ResyncRequest"];
        /** CodeIn */
        CodeIn: {
            /** Code */
            code: string;
        };
        /**
         * ConnectOut
         * @description Where to open the bot, with a code that works once for a quarter of an hour.
         */
        ConnectOut: {
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /** Url */
            url: string;
        };
        /** ConnectionChangedMessage */
        ConnectionChangedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["ConnectionEventOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "connection.changed";
        };
        /** ConnectionEventOut */
        ConnectionEventOut: {
            /** Component */
            component: string;
            /** Connected */
            connected: boolean;
            /** Detail */
            detail: string | null;
        };
        /** ConnectionOut */
        ConnectionOut: {
            /** Connected */
            connected: boolean;
            /** Detail */
            detail: string | null;
            /**
             * Since
             * Format: date-time
             */
            since: string;
        };
        /** ConsolidationOut */
        ConsolidationOut: {
            breakout: components["schemas"]["BreakoutOut"] | null;
            /** Candles */
            candles: number;
            /**
             * End
             * Format: date-time
             * @description The end of its last candle.
             */
            end: string;
            /**
             * Ended
             * @enum {string}
             */
            ended: "breakout" | "gap" | "end";
            /**
             * First
             * Format: date-time
             * @description Its first candle.
             */
            first: string;
            /**
             * Found
             * Format: date-time
             * @description When the pattern was complete.
             */
            found: string;
            /** High */
            high: number;
            /** Low */
            low: number;
        };
        /** ControlsChangedMessage */
        ControlsChangedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["ControlsOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "controls.changed";
        };
        /** ControlsOut */
        ControlsOut: {
            /** Group Limits */
            group_limits: {
                [key: string]: components["schemas"]["GroupRiskLimitsOut"];
            };
            /** Kill Switch */
            kill_switch: boolean;
            limits: components["schemas"]["RiskLimitsOut"];
            /** Paused Groups */
            paused_groups: number[];
        };
        /**
         * DayOut
         * @description The day the daily limits count, for the account in use.
         */
        DayOut: {
            account_type: components["schemas"]["AccountType"];
            /**
             * By Broker
             * @description Net result since `since` per broker (`quotex`, `deriv`).
             */
            by_broker?: {
                [key: string]: string;
            };
            /**
             * Pnl
             * @description Net result since `since` on every broker added up; negative is a loss. Each broker's own figure is in `by_broker` (the daily limits count per broker).
             */
            pnl: string;
            /**
             * Since
             * Format: date-time
             */
            since: string;
        };
        /**
         * Delimiter
         * @enum {string}
         */
        Delimiter: "comma" | "semicolon";
        /** DepthOut */
        DepthOut: {
            /** Avg Chain Profit */
            avg_chain_profit: string | null;
            /** Chains */
            chains: number;
            /** Completed */
            completed: number;
            /** Exhausted */
            exhausted: number;
            filter: components["schemas"]["FilterOut"];
            /** Other */
            other: number;
            /** Steps */
            steps: components["schemas"]["DepthRowOut"][];
        };
        /** DepthRowOut */
        DepthRowOut: {
            /** Chain Profit Ending Here */
            chain_profit_ending_here: string;
            /** Chains Ending Here */
            chains_ending_here: number;
            /** Chains Reaching */
            chains_reaching: number;
            /** Chains Won Here */
            chains_won_here: number;
            /** Losses */
            losses: number;
            /** Profit */
            profit: string;
            /** Share Of Chains */
            share_of_chains: number;
            /** Staked */
            staked: string;
            /**
             * Step
             * @description Trade number in the chain; 1 is the original signal's trade.
             */
            step: number;
            /** Trades */
            trades: number;
            /** Wins */
            wins: number;
        };
        /** DerivAccountOut */
        DerivAccountOut: {
            /**
             * Account Id
             * @description Deriv's account number, like VRTC1234 or CR5678.
             */
            account_id: string;
            account_type: components["schemas"]["AccountType"];
            /**
             * Balance
             * @description When Deriv's account list gives it.
             */
            balance: string | null;
            /** Currency */
            currency: string | null;
        };
        /** DerivAssetOut */
        DerivAssetOut: {
            /**
             * Asset
             * @description The name to use in a session: EURUSD, R_75.
             */
            asset: string;
            /** Is Open */
            is_open: boolean;
            /**
             * Lengths
             * @description The Rise/Fall trade lengths it allows; null while they are not known yet.
             */
            lengths: components["schemas"]["LengthOut"][] | null;
            /**
             * Market
             * @description forex, synthetic_index, ...
             */
            market: string;
            /**
             * Name
             * @description Deriv's own name: EUR/USD, Volatility 75 Index.
             */
            name: string;
        };
        /** DerivAssetsOut */
        DerivAssetsOut: {
            /** Available */
            available: boolean;
            /** Items */
            items: components["schemas"]["DerivAssetOut"][];
            /**
             * Reason
             * @description Why there is no list, in words.
             */
            reason: string | null;
        };
        /** DerivCheckIn */
        DerivCheckIn: {
            /**
             * @description Which stored token to check: demo or real.
             * @default demo
             */
            account_type: components["schemas"]["AccountType"];
        };
        /**
         * Direction
         * @enum {string}
         */
        Direction: "call" | "put";
        /** DownloadIn */
        DownloadIn: {
            /** Asset */
            asset: string;
            /**
             * End
             * Format: date-time
             */
            end: string;
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /** DownloadOut */
        DownloadOut: {
            /** Asset */
            asset: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * End
             * Format: date-time
             */
            end: string;
            /** Error */
            error: string | null;
            /** Finished At */
            finished_at: string | null;
            /** Id */
            id: number;
            /**
             * Note
             * @description E.g. where Deriv's history starts.
             */
            note: string | null;
            /**
             * Progress
             * @description Share of the period downloaded so far.
             */
            progress: number;
            /**
             * Start
             * Format: date-time
             */
            start: string;
            /**
             * State
             * @enum {string}
             */
            state: "running" | "done" | "failed" | "cancelled";
            /**
             * Ticks
             * @description New prices stored by this download.
             */
            ticks: number;
        };
        /** DownloadsOut */
        DownloadsOut: {
            /** Items */
            items: components["schemas"]["DownloadOut"][];
        };
        /** DrawdownOut */
        DrawdownOut: {
            /** Current Amount */
            current_amount: string;
            /** Max Amount */
            max_amount: string;
            /**
             * Peak Day
             * @description Null when the high point was the start of the range.
             */
            peak_day: string | null;
            /** Trough Day */
            trough_day: string | null;
        };
        /** EngineOut */
        EngineOut: {
            /**
             * Desired
             * @description It is started again when the application starts.
             */
            desired: boolean;
            /**
             * Error
             * @description Why the last start failed, in words.
             */
            error: string | null;
            /**
             * Logins
             * @description The logins it would use, never their values.
             */
            logins: components["schemas"]["LoginItemOut"][];
            /**
             * Missing Logins
             * @description Every required login not there yet (the engine cannot start while any is).
             */
            missing_logins: string[];
            /** Real Trading Allowed */
            real_trading_allowed: boolean;
            /** Since */
            since: string | null;
            /**
             * Start Needs
             * @description Empty when a broker is ready. Otherwise each broker with the pieces it still lacks, the closest first: those of any ONE broker are enough (decision D-75).
             */
            start_needs: components["schemas"]["BrokerNeedOut"][];
            /**
             * State
             * @enum {string}
             */
            state: "stopped" | "starting" | "running" | "stopping" | "failed";
        };
        /** EngineStatus */
        EngineStatus: {
            /** Enabled */
            enabled: boolean;
            /**
             * Error
             * @default null
             */
            error: string | null;
            /** Running */
            running: boolean;
            /**
             * State
             * @default stopped
             * @enum {string}
             */
            state: "stopped" | "starting" | "running" | "stopping" | "failed";
        };
        /** EnvImportOut */
        EnvImportOut: {
            /**
             * Imported
             * @description The logins moved just now.
             */
            imported: string[];
            /** Items */
            items: components["schemas"]["EnvLoginOut"][];
        };
        /** EnvLoginOut */
        EnvLoginOut: {
            /**
             * In Env
             * @description backend/.env still has a value for it.
             */
            in_env: boolean;
            /** Label */
            label: string;
            /**
             * Stored
             * @description The encrypted store has one (it wins over .env).
             */
            stored: boolean;
        };
        /** EnvLoginsOut */
        EnvLoginsOut: {
            /** Items */
            items: components["schemas"]["EnvLoginOut"][];
        };
        /** EquityOut */
        EquityOut: {
            filter: components["schemas"]["FilterOut"];
            /** Points */
            points: components["schemas"]["app__api__schemas__reports__EquityPointOut"][];
        };
        /** ErrorBody */
        ErrorBody: {
            error: components["schemas"]["ErrorDetail"];
        };
        /**
         * ErrorDetail
         * @description `code` is stable and meant for programs; `message` is for the owner to read.
         */
        ErrorDetail: {
            /** Code */
            code: string;
            /** Details */
            details?: components["schemas"]["FieldProblem"][] | {
                [key: string]: unknown;
            } | null;
            /** Message */
            message: string;
        };
        /** ExpectationOut */
        ExpectationOut: {
            /** Actual Win Rate */
            actual_win_rate: number | null;
            /** Breakeven Win Rate */
            breakeven_win_rate: number | null;
            /** Edge */
            edge: number | null;
            /**
             * Verdict
             * @enum {string}
             */
            verdict: "not_enough_data" | "consistent_with_break_even" | "above_break_even" | "below_break_even";
            /** Z Score */
            z_score: number | null;
        };
        /** FieldProblem */
        FieldProblem: {
            /** Field */
            field: string;
            /** Message */
            message: string;
        };
        /**
         * FilterOut
         * @description The filters the numbers below were computed with, echoed back.
         */
        FilterOut: {
            account_type: components["schemas"]["AccountType"];
            /** Asset */
            asset: string | null;
            /** @description Only this broker's trades; null when every broker's were added together. */
            broker: components["schemas"]["Broker"] | null;
            /** Group Id */
            group_id: number | null;
            /** Session Id */
            session_id: number | null;
            /** Since */
            since: string | null;
            strategy: components["schemas"]["Strategy"] | null;
            /** Until */
            until: string | null;
            /** Utc Offset Minutes */
            utc_offset_minutes: number;
        };
        /** ForgotIn */
        ForgotIn: {
            /** Username */
            username: string;
        };
        /** ForgotOut */
        ForgotOut: {
            /** Message */
            message: string;
        };
        /** GroupCreateIn */
        GroupCreateIn: {
            /**
             * @description Where its trades are placed: `quotex` or `deriv` (decision D-75).
             * @default quotex
             */
            broker: components["schemas"]["Broker"];
            /**
             * Enabled
             * @default true
             */
            enabled: boolean;
            settings: components["schemas"]["GroupSettingsIn"];
            /**
             * Telegram Chat Id
             * @description Find it with `npm run telegram:dialogs`.
             */
            telegram_chat_id: number;
            /** Title */
            title: string;
        };
        /** GroupOut */
        GroupOut: {
            /** Active Chains */
            active_chains: number;
            broker: components["schemas"]["Broker"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Enabled */
            enabled: boolean;
            /** Id */
            id: number;
            /** Paused */
            paused: boolean;
            settings: components["schemas"]["GroupSettingsOut"] | null;
            /** Telegram Chat Id */
            telegram_chat_id: number;
            /** Title */
            title: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * GroupRiskLimitsIn
         * @description Limits of one group, on top of the global ones. Leave a field out (null) for no limit.
         */
        GroupRiskLimitsIn: {
            /** Daily Profit Target */
            daily_profit_target?: number | string | null;
            /** Daily Stop Loss */
            daily_stop_loss?: number | string | null;
            /** Max Stake */
            max_stake?: number | string | null;
        };
        /** GroupRiskLimitsOut */
        GroupRiskLimitsOut: {
            /** Daily Profit Target */
            daily_profit_target: string | null;
            /** Daily Stop Loss */
            daily_stop_loss: string | null;
            /** Max Stake */
            max_stake: string | null;
        };
        /**
         * GroupSettingsIn
         * @description docs/DOMAIN.md section 5. There must be exactly one multiplier per step.
         */
        GroupSettingsIn: {
            /**
             * Allow Opposite Pair
             * @description Flip strategies only: while one chain runs, accept one more for the opposite direction on the same asset (two chains at most).
             * @default false
             */
            allow_opposite_pair: boolean;
            asset_suffix_mode: components["schemas"]["AssetSuffixMode"];
            /** Base Stake */
            base_stake: number | string;
            /**
             * Custom Pattern
             * @description `custom` only: one entry per trade; true means the opposite of the first trade. The first entry is always false.
             */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /**
             * Min Payout Pct
             * @default 0
             */
            min_payout_pct: number;
            /** Multipliers */
            multipliers?: (number | string)[];
            /**
             * Parser
             * @default legacy_v1
             */
            parser: string;
            strategy: components["schemas"]["Strategy"];
            /**
             * Timezone
             * @description `UTC-3`, `UTC+5:30` or an IANA zone name.
             */
            timezone: string;
        };
        /** GroupSettingsOut */
        GroupSettingsOut: {
            /** Allow Opposite Pair */
            allow_opposite_pair: boolean;
            asset_suffix_mode: components["schemas"]["AssetSuffixMode"];
            /** Base Stake */
            base_stake: string;
            /** Custom Pattern */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /** Min Payout Pct */
            min_payout_pct: number;
            /** Multipliers */
            multipliers: string[];
            /** Parser */
            parser: string;
            strategy: components["schemas"]["Strategy"];
            /** Timezone */
            timezone: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * GroupUpdateIn
         * @description Replaces the group's title, enabled flag and settings. The chat cannot be changed: that
         *     would be a different group.
         */
        GroupUpdateIn: {
            /**
             * @description Where its trades are placed: `quotex` or `deriv` (decision D-75).
             * @default quotex
             */
            broker: components["schemas"]["Broker"];
            /** Enabled */
            enabled: boolean;
            settings: components["schemas"]["GroupSettingsIn"];
            /** Title */
            title: string;
        };
        /** HealthResponse */
        HealthResponse: {
            /** Background Tasks */
            background_tasks: number;
            /**
             * Database
             * @enum {string}
             */
            database: "ok" | "unavailable";
            deriv?: components["schemas"]["ConnectionOut"] | null;
            engine: components["schemas"]["EngineStatus"];
            /** Environment */
            environment: string;
            /** Events Published */
            events_published: number;
            /** Last Event At */
            last_event_at?: string | null;
            /**
             * Problems
             * @default []
             */
            problems: string[];
            quotex?: components["schemas"]["ConnectionOut"] | null;
            /**
             * Status
             * @enum {string}
             */
            status: "ok" | "degraded";
            telegram?: components["schemas"]["ConnectionOut"] | null;
            /** Version */
            version: string;
            writer: components["schemas"]["WriterHealth"] | null;
            /**
             * Ws Clients
             * @default 0
             */
            ws_clients: number;
        };
        /** HeartbeatMessage */
        HeartbeatMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "heartbeat";
        };
        /**
         * HistoryEntryOut
         * @description One row of the trade history: the opening trade or pair and everything that followed.
         *     `profit` counts the trades that have a result.
         */
        HistoryEntryOut: {
            /** Ended At */
            ended_at: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Legs */
            legs: components["schemas"]["HistoryLegOut"][];
            outcome: components["schemas"]["HistoryOutcome"];
            /** Profit */
            profit: string;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
        };
        /**
         * HistoryLegOut
         * @description One side of a history entry: a chain and its trades, in step order.
         */
        HistoryLegOut: {
            chain: components["schemas"]["ChainOut"];
            /** Profit */
            profit: string;
            /** Trades */
            trades: components["schemas"]["TradeOut"][];
        };
        /**
         * HistoryOutcome
         * @description How a whole row of the trade history ended.
         * @enum {string}
         */
        HistoryOutcome: "running" | "profit" | "loss" | "even" | "unknown" | "not_placed";
        /** InvitationIn */
        InvitationIn: {
            /**
             * Hours
             * @description How long it works.
             * @default 72
             */
            hours: number;
            /**
             * Note
             * @description Whom it is for.
             */
            note?: string | null;
        };
        /**
         * JobChangedMessage
         * @description A price download or a backtest moved on (decision D-84): refetch it.
         */
        JobChangedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["JobEventOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "job.changed";
        };
        /** JobEventOut */
        JobEventOut: {
            /** Detail */
            detail: string | null;
            /** Job Id */
            job_id: number;
            /**
             * Kind
             * @enum {string}
             */
            kind: "download" | "backtest";
            /** State */
            state: string;
        };
        /** KillSwitchIn */
        KillSwitchIn: {
            /**
             * Stop Chains
             * @description Also end the running chains now (their open trades still settle).
             * @default false
             */
            stop_chains: boolean;
        };
        /** LengthOut */
        LengthOut: {
            /** Max S */
            max_s: number;
            /** Min S */
            min_s: number;
        };
        /** LinkCheckIn */
        LinkCheckIn: {
            /**
             * Secret
             * @description The secret of a link.
             */
            secret: string;
        };
        /**
         * LinkCreatedOut
         * @description A new link. `url` holds its secret and is shown once: it is not stored and cannot be read
         *     again, only cancelled and replaced.
         */
        LinkCreatedOut: {
            link: components["schemas"]["LinkOut"];
            /**
             * Telegram Url
             * @description An invitation only, when the bot works: opens the bot with the same secret (`t.me/<bot>?start=...`). Send either address; whichever is used first uses it up.
             */
            telegram_url?: string | null;
            /** Url */
            url: string;
        };
        /**
         * LinkKind
         * @description What a one-time link is for (decision D-88).
         * @enum {string}
         */
        LinkKind: "invite" | "reset" | "connect";
        /** LinkOut */
        LinkOut: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Created By */
            created_by: string;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /** Id */
            id: number;
            kind: components["schemas"]["LinkKind"];
            /** Note */
            note: string | null;
            /**
             * State
             * @enum {string}
             */
            state: "pending" | "used" | "expired" | "cancelled";
            /** Used At */
            used_at: string | null;
            /**
             * Used By
             * @description The person an invitation made.
             */
            used_by: string | null;
            /**
             * User
             * @description A reset link's person.
             */
            user: string | null;
        };
        /**
         * LinkPreviewOut
         * @description What a person sees when they open a link, before choosing anything.
         */
        LinkPreviewOut: {
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /** Invited By */
            invited_by: string;
            kind: components["schemas"]["LinkKind"];
            /**
             * Username
             * @description A reset link's person.
             */
            username: string | null;
        };
        /** LinksOut */
        LinksOut: {
            /** Items */
            items: components["schemas"]["LinkOut"][];
        };
        /** LoginIn */
        LoginIn: {
            /** Password */
            password: string;
            /** Username */
            username: string;
        };
        /** LoginItemOut */
        LoginItemOut: {
            /** Label */
            label: string;
            /** Present */
            present: boolean;
            /**
             * Required
             * @description The engine cannot start without it.
             */
            required: boolean;
            /**
             * Source
             * @enum {string}
             */
            source: "dashboard" | ".env" | ".session file" | "missing" | "unreadable";
        };
        /**
         * LoginStatusOut
         * @description Where the Telegram login is. Never the login itself.
         */
        LoginStatusOut: {
            /**
             * Configured
             * @description The API id and hash are stored, so a login can begin.
             */
            configured: boolean;
            /**
             * Delivery
             * @description Where Telegram says it sent the code, in words.
             */
            delivery: string | null;
            /**
             * Engine Running
             * @description Logging in or out needs the engine stopped.
             */
            engine_running: boolean;
            /**
             * Phone Hint
             * @description The phone number with its middle hidden.
             */
            phone_hint: string | null;
            /**
             * Problem
             * @description Why a stored login cannot be used.
             */
            problem: string | null;
            /**
             * Resends Left
             * @description How many more times the code can be sent another way.
             */
            resends_left: number;
            /**
             * State
             * @enum {string}
             */
            state: "logged_out" | "code_sent" | "password_needed" | "logged_in";
        };
        /**
         * MarketNowOut
         * @description What the market of a running trend session is doing.
         */
        MarketNowOut: {
            /**
             * Direction
             * @description `trending`: the way it broke out.
             */
            direction: ("up" | "down") | null;
            /**
             * High
             * @description `consolidating`: the top of its range.
             */
            high: number | null;
            /** Low */
            low: number | null;
            /**
             * May Open
             * @description Whether a pair may open now.
             */
            may_open: boolean;
            phase: components["schemas"]["MarketPhase"];
            /**
             * Since
             * @description `trending`: when the breakout was known.
             */
            since: string | null;
            /**
             * Text
             * @description The same, in words.
             */
            text: string;
            /**
             * Until
             * @description `trending`: when it gets too old to open pairs (null: no limit).
             */
            until: string | null;
        };
        /**
         * MarketPhase
         * @enum {string}
         */
        MarketPhase: "loading" | "waiting" | "searching" | "consolidating" | "trending";
        /**
         * MarketRulesIn
         * @description What counts as a consolidation and a breakout (docs/DOMAIN.md, section 9).
         */
        MarketRulesIn: {
            /** @default close */
            breakout_by: components["schemas"]["BreakBy"];
            /**
             * Breakout Candles
             * @default 2
             */
            breakout_candles: number;
            /**
             * Candles
             * @description Candles in the pattern.
             * @default 5
             */
            candles: number;
            /**
             * Misses
             * @description `mixed`: candles that may not alternate.
             * @default 1
             */
            misses: number;
            /**
             * Net Share
             * @description `choppy`: the largest net move, as a share.
             * @default 0.2
             */
            net_share: number;
            /** @default alternating */
            pattern: components["schemas"]["Pattern"];
            /**
             * Width
             * @description `tight`: the range, in average candles.
             * @default 2
             */
            width: number;
        };
        /** MarketStatsOut */
        MarketStatsOut: {
            /** @description The same, from any candle: the comparison. */
            any_wait: components["schemas"]["SpreadOut"];
            /**
             * Break Even
             * @description The share of wins that pays for the losses at 88%.
             */
            break_even: number;
            /** Breakouts */
            breakouts: number;
            /** Candles */
            candles: number;
            /** Consolidations */
            consolidations: number;
            /** Deep */
            deep: number;
            /** @description Flip pairs started at any candle that went deep. */
            deep_any: components["schemas"]["RateOut"];
            /** @description ... started in a known consolidation. */
            deep_consolidation: components["schemas"]["RateOut"];
            /** @description ... started while trending. */
            deep_trend: components["schemas"]["RateOut"];
            /** @description Candles of the stretches that took pairs deep that lie in a consolidation. */
            described: components["schemas"]["RateOut"];
            /** @description The candle after a breakout went its way. */
            first_with: components["schemas"]["RateOut"];
            /**
             * In Consolidation
             * @description Share of the candles inside a consolidation.
             */
            in_consolidation: number;
            /** @description Candles from a breakout until the next consolidation was found. */
            trend_wait: components["schemas"]["SpreadOut"];
            /** @description The trends' candles that went the breakout's way. */
            trend_with: components["schemas"]["RateOut"];
        };
        /** MetricsOut */
        MetricsOut: {
            /** Avg Payout Pct */
            avg_payout_pct: number | null;
            /** Avg Stake */
            avg_stake: string | null;
            /** Draws */
            draws: number;
            /** Losses */
            losses: number;
            /**
             * Profit
             * @description Net result; negative is a loss.
             */
            profit: string;
            /**
             * Roi
             * @description profit / staked; null when nothing was staked.
             */
            roi: number | null;
            /**
             * Sample
             * @description How much to trust the numbers: tiny (< 10 trades), small (< 30), ok.
             * @enum {string}
             */
            sample: "tiny" | "small" | "ok";
            /**
             * Staked
             * @description Total stake of these trades.
             */
            staked: string;
            /**
             * Trades
             * @description Trades with a known result.
             */
            trades: number;
            /**
             * Win Rate
             * @description wins / trades, 0 to 1; null with no trades.
             */
            win_rate: number | null;
            /** Wins */
            wins: number;
        };
        /** NotCountedOut */
        NotCountedOut: {
            /** Failed */
            failed: number;
            /** Open */
            open: number;
            /** Unknown */
            unknown: number;
        };
        /**
         * OpenRule
         * @description When a session, or a backtest, opens its pairs (decision D-85).
         * @enum {string}
         */
        OpenRule: "window" | "breakout";
        /** Page[ChainOut] */
        Page_ChainOut_: {
            /** Items */
            items: components["schemas"]["ChainOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[GroupOut] */
        Page_GroupOut_: {
            /** Items */
            items: components["schemas"]["GroupOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[HistoryEntryOut] */
        Page_HistoryEntryOut_: {
            /** Items */
            items: components["schemas"]["HistoryEntryOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[RiskEventOut] */
        Page_RiskEventOut_: {
            /** Items */
            items: components["schemas"]["RiskEventOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[SessionOut] */
        Page_SessionOut_: {
            /** Items */
            items: components["schemas"]["SessionOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[SessionRunOut] */
        Page_SessionRunOut_: {
            /** Items */
            items: components["schemas"]["SessionRunOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[SignalOut] */
        Page_SignalOut_: {
            /** Items */
            items: components["schemas"]["SignalOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[SimulationEntryOut] */
        Page_SimulationEntryOut_: {
            /** Items */
            items: components["schemas"]["SimulationEntryOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** Page[TradeOut] */
        Page_TradeOut_: {
            /** Items */
            items: components["schemas"]["TradeOut"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /** Total */
            total: number;
        };
        /** PasswordChangeIn */
        PasswordChangeIn: {
            /** Current Password */
            current_password: string;
            /** New Password */
            new_password: string;
        };
        /**
         * Pattern
         * @enum {string}
         */
        Pattern: "alternating" | "mixed" | "tight" | "overlap" | "choppy";
        /**
         * PatternIn
         * @description `pattern[i]` is true when trade i goes the opposite way to the first trade.
         */
        PatternIn: {
            /** Name */
            name: string;
            /**
             * Pattern
             * @description One entry per trade; the first is always false (the signal's own direction).
             */
            pattern: boolean[];
        };
        /** PatternOut */
        PatternOut: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Pattern */
            pattern: boolean[];
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** PatternsOut */
        PatternsOut: {
            /**
             * Items
             * @description Each pattern with its default settings.
             */
            items: components["schemas"]["MarketRulesIn"][];
        };
        /** PeopleOut */
        PeopleOut: {
            /** People */
            people: components["schemas"]["PersonOut"][];
            /** Requests */
            requests: components["schemas"]["ResetRequestOut"][];
        };
        /**
         * PersonOut
         * @description What the admin sees of a person: their status, never their trades, balances or logins.
         */
        PersonOut: {
            /** @description The account their engine is on; demo if off. */
            account_type: components["schemas"]["AccountType"];
            /** Active */
            active: boolean;
            /** Brokers Connected */
            brokers_connected: string[];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Engine Running */
            engine_running: boolean;
            /** Id */
            id: number;
            /** Last Seen At */
            last_seen_at: string | null;
            /**
             * Reset Requested
             * @description They used "Forgot password?" and wait for a link.
             */
            reset_requested: boolean;
            role: components["schemas"]["UserRole"];
            /**
             * Telegram Blocked
             * @description Telegram refused a message: they blocked the bot.
             */
            telegram_blocked: boolean;
            /**
             * Telegram Connected
             * @description The bot can write to them (they pressed Start).
             */
            telegram_connected: boolean;
            /**
             * Telegram Username
             * @description Where to send them a link, if they said.
             */
            telegram_username: string | null;
            /** Username */
            username: string;
        };
        /** PhoneIn */
        PhoneIn: {
            /**
             * Phone
             * @description International format.
             */
            phone: string;
        };
        /** PinIn */
        PinIn: {
            /**
             * Pin
             * @description The digits Quotex e-mailed.
             */
            pin: string;
        };
        /** PriceAssetOut */
        PriceAssetOut: {
            /** Asset */
            asset: string;
            /**
             * First
             * @description The oldest stored price.
             */
            first: string | null;
            /** Last */
            last: string | null;
            /**
             * Ranges
             * @description The periods downloaded, oldest first.
             */
            ranges: components["schemas"]["PriceRangeOut"][];
            /**
             * Ticks
             * @description Prices stored.
             */
            ticks: number;
        };
        /** PriceRangeOut */
        PriceRangeOut: {
            /**
             * End
             * Format: date-time
             */
            end: string;
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /** PricesOut */
        PricesOut: {
            /** Items */
            items: components["schemas"]["PriceAssetOut"][];
            running: components["schemas"]["DownloadOut"] | null;
        };
        /** ProfileIn */
        ProfileIn: {
            /** Telegram Username */
            telegram_username?: string | null;
        };
        /** QuotexLoginOut */
        QuotexLoginOut: {
            /**
             * Configured
             * @description An email and a password are stored, so a login can begin.
             */
            configured: boolean;
            /**
             * Engine Running
             * @description Logging in or out needs the engine stopped.
             */
            engine_running: boolean;
            /**
             * Message
             * @description Why the last login did not work, in words.
             */
            message: string | null;
            /**
             * Pin Prompt
             * @description What Quotex asks for, in its own words.
             */
            pin_prompt: string | null;
            /**
             * State
             * @enum {string}
             */
            state: "logged_out" | "working" | "pin_needed" | "logged_in";
        };
        /** RateOut */
        RateOut: {
            /** High */
            high: number;
            /** Hits */
            hits: number;
            /**
             * Low
             * @description The 95% range: below this is unlikely.
             */
            low: number;
            /** Share */
            share: number;
            /** Total */
            total: number;
        };
        /** RealTradingIn */
        RealTradingIn: {
            /** Allowed */
            allowed: boolean;
            /**
             * Password
             * @description The owner's own password.
             */
            password: string;
        };
        /**
         * RepeatKind
         * @enum {string}
         */
        RepeatKind: "once" | "weekdays";
        /** ResetLinkIn */
        ResetLinkIn: {
            /**
             * Hours
             * @description How long it works.
             * @default 1
             */
            hours: number;
        };
        /** ResetRequestOut */
        ResetRequestOut: {
            /** Id */
            id: number;
            /**
             * Requested At
             * Format: date-time
             */
            requested_at: string;
            /** Telegram Connected */
            telegram_connected: boolean;
            /** Telegram Username */
            telegram_username: string | null;
            /** User Id */
            user_id: number;
            /** Username */
            username: string;
        };
        /** ResetUseIn */
        ResetUseIn: {
            /** Password */
            password: string;
            /**
             * Secret
             * @description The secret of a link.
             */
            secret: string;
        };
        /**
         * ResyncRequest
         * @description The only message a client may send.
         */
        ResyncRequest: {
            /**
             * Type
             * @constant
             */
            type: "resync";
        };
        /** RiskEventOut */
        RiskEventOut: {
            /** Details */
            details: {
                [key: string]: unknown;
            } | null;
            /** Group Id */
            group_id: number | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Kind */
            kind: string;
            /** Message */
            message: string;
            /**
             * Occurred At
             * Format: date-time
             */
            occurred_at: string;
        };
        /**
         * RiskLimitsIn
         * @description The global limits. Null means no limit. Reaching `max_*` is allowed, exceeding it is not;
         *     reaching the daily stop-loss or profit target ends trading for the day (decision D-37).
         */
        RiskLimitsIn: {
            /** Daily Profit Target */
            daily_profit_target?: number | string | null;
            /** Daily Stop Loss */
            daily_stop_loss?: number | string | null;
            /** Max Chain Trades */
            max_chain_trades?: number | null;
            /** Max Concurrent Trades */
            max_concurrent_trades?: number | null;
            /** Max Exposure */
            max_exposure?: number | string | null;
            /** Max Stake */
            max_stake?: number | string | null;
            /**
             * Reset Time
             * Format: time
             * @default 00:00:00
             */
            reset_time: string;
            /**
             * Reset Timezone
             * @default UTC
             */
            reset_timezone: string;
        };
        /** RiskLimitsOut */
        RiskLimitsOut: {
            /** Daily Profit Target */
            daily_profit_target: string | null;
            /** Daily Stop Loss */
            daily_stop_loss: string | null;
            /** Max Chain Trades */
            max_chain_trades: number | null;
            /** Max Concurrent Trades */
            max_concurrent_trades: number | null;
            /** Max Exposure */
            max_exposure: string | null;
            /** Max Stake */
            max_stake: string | null;
            /**
             * Reset Time
             * @description HH:MM in `reset_timezone`.
             */
            reset_time: string;
            /** Reset Timezone */
            reset_timezone: string;
        };
        /** RiskOut */
        RiskOut: {
            controls: components["schemas"]["ControlsOut"];
            /** @description Null while the engine is not running. */
            day: components["schemas"]["app__api__schemas__risk__DayOut"] | null;
            /** Open Exposure */
            open_exposure: string | null;
            /** Open Trades */
            open_trades: number | null;
        };
        /** RiskTrippedMessage */
        RiskTrippedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["RiskEventOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "risk.tripped";
        };
        /**
         * RunEndReason
         * @enum {string}
         */
        RunEndReason: "window_ended" | "profit_target" | "loss_limit" | "max_pairs" | "stopped" | "kill_switch" | "engine_stopped" | "interrupted" | "error";
        /**
         * RunState
         * @enum {string}
         */
        RunState: "running" | "stopping" | "ended";
        /** SampleGuideOut */
        SampleGuideOut: {
            /**
             * Small Below
             * @default 30
             */
            small_below: number;
            /**
             * Tiny Below
             * @default 10
             */
            tiny_below: number;
        };
        /** ScanIn */
        ScanIn: {
            /** Asset */
            asset: string;
            /**
             * Deep
             * @description Trades lost in a row that count as deep.
             * @default 6
             */
            deep: number;
            /**
             * End
             * Format: date-time
             * @description At most 31 days after `start`.
             */
            end: string;
            /**
             * Length
             * @description Seconds per candle.
             * @default 60
             */
            length: number;
            rules?: components["schemas"]["MarketRulesIn"];
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /** ScanOut */
        ScanOut: {
            /** Asset */
            asset: string;
            /** Consolidations */
            consolidations: components["schemas"]["ConsolidationOut"][];
            /**
             * End
             * Format: date-time
             */
            end: string;
            /** Length */
            length: number;
            rules: components["schemas"]["MarketRulesIn"];
            /**
             * Start
             * Format: date-time
             */
            start: string;
            stats: components["schemas"]["MarketStatsOut"];
            /** Trends */
            trends: components["schemas"]["TrendOut"][];
        };
        /** SecretIn */
        SecretIn: {
            /** Value */
            value: string;
        };
        /** SecretItemOut */
        SecretItemOut: {
            /**
             * Group
             * @enum {string}
             */
            group: "logins" | "telegram" | "deriv";
            /** Help */
            help: string;
            /** Is Set */
            is_set: boolean;
            /** Label */
            label: string;
            /** Name */
            name: string;
            /** Readable */
            readable: boolean;
            /** Updated At */
            updated_at: string | null;
        };
        /** SecretsOut */
        SecretsOut: {
            /** Items */
            items: components["schemas"]["SecretItemOut"][];
            /**
             * Key
             * @enum {string}
             */
            key: "ok" | "missing" | "invalid";
        };
        /**
         * SendResetOut
         * @description What happened when the bot was asked to send a reset link.
         */
        SendResetOut: {
            /** Message */
            message: string;
            /**
             * Outcome
             * @enum {string}
             */
            outcome: "sent" | "blocked" | "failed" | "not_connected" | "unavailable";
        };
        /**
         * ServerMessage
         * @description Every message the server can send on /ws; see app/api/schemas/ws.py.
         */
        ServerMessage: components["schemas"]["SnapshotMessage"] | components["schemas"]["HeartbeatMessage"] | components["schemas"]["SignalReceivedMessage"] | components["schemas"]["ChainStartedMessage"] | components["schemas"]["ChainAdvancedMessage"] | components["schemas"]["ChainEndedMessage"] | components["schemas"]["TradeOpenedMessage"] | components["schemas"]["TradeSettledMessage"] | components["schemas"]["RiskTrippedMessage"] | components["schemas"]["BalanceUpdatedMessage"] | components["schemas"]["ConnectionChangedMessage"] | components["schemas"]["AccountChangedMessage"] | components["schemas"]["ControlsChangedMessage"] | components["schemas"]["SessionRunMessage"] | components["schemas"]["JobChangedMessage"];
        /** SessionIn */
        SessionIn: {
            /**
             * Asset
             * @description Quotex: `EURUSD` or `EURUSD_otc`. Deriv: a forex pair (`EURUSD`, 15 minutes or more) or a synthetic index (`R_75`, `1HZ100V`, 1 minute or more).
             */
            asset: string;
            /**
             * @description Where its trades are placed: `quotex` or `deriv` (decision D-75).
             * @default quotex
             */
            broker: components["schemas"]["Broker"];
            /**
             * Duration S
             * @description The trade length in seconds, also the candle length: 60, 120, 180, 300, 600, 900, 1800, 3600 or 14400.
             */
            duration_s: number;
            /**
             * Enabled
             * @default true
             */
            enabled: boolean;
            /**
             * End Time
             * Format: time
             * @description Wall-clock time in `timezone`. Before `start_time` means the window crosses midnight.
             */
            end_time: string;
            /**
             * Loss Limit
             * @description The session stops opening pairs when its loss reaches this. Chains already running finish, so this does not cap the total loss.
             */
            loss_limit?: number | string | null;
            /** @description `breakout`: what counts as a consolidation and a breakout. */
            market?: components["schemas"]["MarketRulesIn"];
            /**
             * Max Open Pairs
             * @description `every_candle` only: at most this many pairs open at once (a pair is open while one of its chains runs); a candle that finds the limit reached is skipped.
             * @default 1
             */
            max_open_pairs: number;
            /** Max Pairs */
            max_pairs?: number | null;
            /**
             * @description `sequential`: one pair at a time, the next after both chains ended (and `pause_s`). `every_candle`: a pair at every candle, up to `max_open_pairs` open at once.
             * @default sequential
             */
            mode: components["schemas"]["SessionMode"];
            /** Name */
            name: string;
            /**
             * @description `window`: pairs all through the window. `breakout`: only while a trend is on, after a breakout out of a consolidation, seen live on candles of the trade length (a real session: Deriv only; trade lengths up to 15 minutes).
             * @default window
             */
            opens: components["schemas"]["OpenRule"];
            /**
             * Pause S
             * @description Seconds to wait after both chains of a pair have ended, before the next pair.
             * @default 0
             */
            pause_s: number;
            /**
             * Profit Target
             * @description The session stops opening pairs when its profit reaches this.
             */
            profit_target?: number | string | null;
            /** @description `once`: the next window only, never again. `weekdays`: on the chosen days. */
            repeat: components["schemas"]["RepeatKind"];
            /**
             * Simulations
             * @description Other ways of trading to simulate beside every run, on the live prices (Deriv and Quotex; a simulation that opens after a breakout on Quotex starts from the live prices alone, so it needs time to warm up).
             */
            simulations?: components["schemas"]["SimulationIn-Input"][];
            /**
             * Start Time
             * Format: time
             * @description Wall-clock time in `timezone`, `HH:MM`.
             */
            start_time: string;
            strategy: components["schemas"]["SessionStrategyIn"];
            /**
             * Timezone
             * @description `UTC-3`, `UTC+5:30` or an IANA zone name.
             */
            timezone: string;
            /**
             * Trend Max Candles
             * @description `breakout`: a trend older than this many candles opens no more pairs (null: until the next consolidation).
             * @default 20
             */
            trend_max_candles: number | null;
            /**
             * Weekdays
             * @description 0 = Monday ... 6 = Sunday. Needed when `repeat` is `weekdays`.
             */
            weekdays?: number[];
        };
        /**
         * SessionMode
         * @enum {string}
         */
        SessionMode: "sequential" | "every_candle";
        /** SessionOut */
        SessionOut: {
            active_run: components["schemas"]["SessionRunOut"] | null;
            /** Asset */
            asset: string;
            broker: components["schemas"]["Broker"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Duration S */
            duration_s: number;
            /** Enabled */
            enabled: boolean;
            /**
             * End Time
             * Format: time
             */
            end_time: string;
            /**
             * Group Id
             * @description The session's hidden group: its chains and trades carry it.
             */
            group_id: number;
            /** Id */
            id: number;
            /** Loss Limit */
            loss_limit: string | null;
            market: components["schemas"]["MarketRulesIn"];
            /** @description The running trend session's view of the market (null otherwise). */
            market_now: components["schemas"]["MarketNowOut"] | null;
            /** Max Open Pairs */
            max_open_pairs: number;
            /** Max Pairs */
            max_pairs: number | null;
            mode: components["schemas"]["SessionMode"];
            /** Name */
            name: string;
            /** Next Window End */
            next_window_end: string | null;
            /**
             * Next Window Start
             * @description When it will start by itself next (null: switched off, or a finished 'once').
             */
            next_window_start: string | null;
            opens: components["schemas"]["OpenRule"];
            /** Pause S */
            pause_s: number;
            /** Profit Target */
            profit_target: string | null;
            repeat: components["schemas"]["RepeatKind"];
            /** @description The simulations still going (null when there are none). */
            simulating: components["schemas"]["SimulatingOut"] | null;
            /**
             * Simulations
             * @description What is simulated beside each run.
             */
            simulations: components["schemas"]["SimulationIn-Output"][];
            /**
             * Start Time
             * Format: time
             */
            start_time: string;
            strategy: components["schemas"]["SessionStrategyOut"] | null;
            /** Timezone */
            timezone: string;
            /** Trend Max Candles */
            trend_max_candles: number | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Warnings */
            warnings: string[];
            /** Weekdays */
            weekdays: number[];
        };
        /**
         * SessionRunMessage
         * @description A trading session's run started, moved on (a pair opened, a target was hit) or ended.
         */
        SessionRunMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["SessionRunOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "session.run";
        };
        /** SessionRunOut */
        SessionRunOut: {
            account_type: components["schemas"]["AccountType"];
            end_reason: components["schemas"]["RunEndReason"] | null;
            /** Ended At */
            ended_at: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Lopsided Pairs
             * @description Pairs where only one leg was ever running.
             */
            lopsided_pairs: number;
            /** Note */
            note: string | null;
            /** Pairs Opened */
            pairs_opened: number;
            /** Profit */
            profit: string;
            /** Rounds Skipped */
            rounds_skipped: number;
            /** Session Id */
            session_id: number;
            /**
             * Simulations
             * @description What was simulated beside the run (filled in the list of runs).
             */
            simulations: components["schemas"]["SimulationOut"][];
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /**
             * Started By
             * @description `schedule` or `manual`.
             */
            started_by: string;
            state: components["schemas"]["RunState"];
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /**
             * Window End
             * Format: date-time
             */
            window_end: string;
        };
        /**
         * SessionStrategyIn
         * @description The strategy part of a session: the same rules as a group's (docs/DOMAIN.md section 5). The
         *     CALL and the PUT of every pair are two chains that each follow it.
         */
        SessionStrategyIn: {
            /** Base Stake */
            base_stake: number | string;
            /**
             * Custom Pattern
             * @description `custom` only: one entry per trade; true means the opposite of the first trade. The first entry is always false.
             */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /**
             * Min Payout Pct
             * @description A round is skipped, and nothing is sent, if the asset pays less than this.
             * @default 0
             */
            min_payout_pct: number;
            /** Multipliers */
            multipliers?: (number | string)[];
            strategy: components["schemas"]["Strategy"];
        };
        /** SessionStrategyOut */
        SessionStrategyOut: {
            /** Base Stake */
            base_stake: string;
            /** Custom Pattern */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /** Min Payout Pct */
            min_payout_pct: number;
            /** Multipliers */
            multipliers: string[];
            strategy: components["schemas"]["Strategy"];
        };
        /** SettingItemOut */
        SettingItemOut: {
            /** Choices */
            choices: string[];
            /** Default Value */
            default_value: string;
            /** Help */
            help: string;
            /** Key */
            key: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "choice" | "text";
            /** Label */
            label: string;
            /**
             * Source
             * @enum {string}
             */
            source: "database" | "environment" | "default";
            /** Value */
            value: string;
        };
        /**
         * SettingsIn
         * @description `null` for a key removes the stored value (back to `.env` or the default).
         */
        SettingsIn: {
            /** Values */
            values: {
                [key: string]: string | null;
            };
        };
        /** SettingsOut */
        SettingsOut: {
            /** Apply Note */
            apply_note: string;
            /** Items */
            items: components["schemas"]["SettingItemOut"][];
        };
        /** SetupIn */
        SetupIn: {
            /** Password */
            password: string;
            /** Setup Code */
            setup_code: string;
            /** Username */
            username: string;
        };
        /**
         * SignalOut
         * @description `raw_text` is untrusted Telegram text: show it as plain text, never as HTML.
         */
        SignalOut: {
            /** Asset */
            asset: string | null;
            direction: components["schemas"]["Direction"] | null;
            /** Duration S */
            duration_s: number | null;
            /** Entry Time */
            entry_time: string | null;
            /** Group Id */
            group_id: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Raw Text */
            raw_text: string;
            /** Reason */
            reason: string | null;
            /**
             * Received At
             * Format: date-time
             */
            received_at: string;
            status: components["schemas"]["SignalStatus"];
            /** Telegram Message Id */
            telegram_message_id: number | null;
        };
        /** SignalReceivedMessage */
        SignalReceivedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["SignalOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "signal.received";
        };
        /**
         * SignalStatus
         * @enum {string}
         */
        SignalStatus: "parsed" | "not_parsed" | "ignored";
        /**
         * SimulatingOut
         * @description The simulations of a session that are still going.
         */
        SimulatingOut: {
            /** Items */
            items: components["schemas"]["SimulationOut"][];
            /** @description The real run they are beside. `ended` when it stopped early on its own target or number of pairs: they go on by their own rules. While it is still going, `active_run` has its current figures. */
            run: components["schemas"]["SessionRunOut"];
        };
        /**
         * SimulationEntryOut
         * @description One row of a simulation's history: a pair it opened and everything that followed.
         */
        SimulationEntryOut: {
            /**
             * Legs
             * @description The CALL side first.
             */
            legs: components["schemas"]["SimulationLegOut"][];
            outcome: components["schemas"]["HistoryOutcome"];
            /** Pair No */
            pair_no: number;
            /** Profit */
            profit: string;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
        };
        /**
         * SimulationIn
         * @description Another way of trading the same market, simulated beside the session (no orders are sent).
         *     Its targets, window, trade length and minimum payout are the session's.
         */
        "SimulationIn-Input": {
            /** Base Stake */
            base_stake: number | string;
            /**
             * Custom Pattern
             * @description `custom` only: one entry per trade; true means the opposite of the first trade. The first entry is always false.
             */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /** Multipliers */
            multipliers?: (number | string)[];
            /**
             * @description `window` or `breakout`, as on the session; `breakout` uses the session's `market` and `trend_max_candles`.
             * @default window
             */
            opens: components["schemas"]["OpenRule"];
            strategy: components["schemas"]["Strategy"];
        };
        /**
         * SimulationIn
         * @description Another way of trading the same market, simulated beside the session (no orders are sent).
         *     Its targets, window, trade length and minimum payout are the session's.
         */
        "SimulationIn-Output": {
            /** Base Stake */
            base_stake: string;
            /**
             * Custom Pattern
             * @description `custom` only: one entry per trade; true means the opposite of the first trade. The first entry is always false.
             */
            custom_pattern?: boolean[] | null;
            /** Max Steps */
            max_steps: number;
            /** Multipliers */
            multipliers?: string[];
            /**
             * @description `window` or `breakout`, as on the session; `breakout` uses the session's `market` and `trend_max_candles`.
             * @default window
             */
            opens: components["schemas"]["OpenRule"];
            strategy: components["schemas"]["Strategy"];
        };
        /**
         * SimulationLegEnd
         * @description How one side of a simulated pair ended, read from its trades.
         * @enum {string}
         */
        SimulationLegEnd: "won" | "exhausted" | "running" | "cut";
        /**
         * SimulationLegOut
         * @description One side of a simulated pair: the trades it took, and how it ended.
         */
        SimulationLegOut: {
            /** @description `won`; `exhausted` (lost its last step); `running` (lost a step, the next is still to come); `cut` (lost a step and no more came: a price was missing, or the simulation was stopped). */
            end: components["schemas"]["SimulationLegEnd"];
            /** @description The direction the side started in. */
            origin: components["schemas"]["Direction"];
            /** Profit */
            profit: string;
            /**
             * Trades
             * @description In step order.
             */
            trades: components["schemas"]["SimulationTradeOut"][];
        };
        /**
         * SimulationOut
         * @description What one simulated way of trading did beside a run. No order was sent.
         */
        SimulationOut: {
            /**
             * Agreed
             * @description Of those, the ones where it gave the broker's answer.
             */
            agreed: number;
            /** Base Stake */
            base_stake: string;
            /**
             * Chains Cut
             * @description Chains that ended because a price could not be read.
             */
            chains_cut: number;
            /**
             * Chains Lost
             * @description Chains that lost every step.
             */
            chains_lost: number;
            /** Chains Won */
            chains_won: number;
            /**
             * Checked
             * @description Real trades of the run the same price rule was applied to.
             */
            checked: number;
            /**
             * Custom Pattern
             * @default null
             */
            custom_pattern: boolean[] | null;
            end_reason: components["schemas"]["RunEndReason"] | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Max Steps */
            max_steps: number;
            /** Multipliers */
            multipliers: string[];
            /** Note */
            note: string | null;
            /** Number */
            number: number;
            opens: components["schemas"]["OpenRule"];
            /** Pairs Opened */
            pairs_opened: number;
            /** Profit */
            profit: string;
            /** Rounds Skipped */
            rounds_skipped: number;
            state: components["schemas"]["RunState"];
            strategy: components["schemas"]["Strategy"];
            /** Trades */
            trades: number;
            /** Trades Won */
            trades_won: number;
        };
        /** SimulationTradeOut */
        SimulationTradeOut: {
            direction: components["schemas"]["Direction"];
            /** Entry */
            entry: number;
            /** Exit */
            exit: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            origin: components["schemas"]["Direction"];
            /** Pair No */
            pair_no: number;
            /** Profit */
            profit: string;
            /**
             * Real Timing
             * @description Started at the second a real trade of the run did.
             */
            real_timing: boolean;
            /** Stake */
            stake: string;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Step */
            step: number;
        };
        /** SkipOut */
        SkipOut: {
            /**
             * Open
             * @description Pairs open at the first of these rounds.
             */
            open: number;
            /**
             * Reason
             * @description `limit`: as many pairs open as allowed; `stopped`: a profit, loss or pair limit of the window had been reached; `no_prices`: no stored prices for the trade.
             * @enum {string}
             */
            reason: "limit" | "stopped" | "no_prices";
            /**
             * Rounds
             * @description Consecutive rounds in which no pair opened.
             */
            rounds: number;
            /**
             * Start
             * Format: date-time
             * @description The first round's candle.
             */
            start: string;
        };
        /** SnapshotMessage */
        SnapshotMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["SnapshotOut"];
            /**
             * Reason
             * @enum {string}
             */
            reason: "connect" | "resync" | "slow_consumer";
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "snapshot";
        };
        /** SnapshotOut */
        SnapshotOut: {
            account_type: components["schemas"]["AccountType"];
            /** @description The balance in use: Quotex's, or the only broker's. See `balances`. */
            balance: components["schemas"]["BalanceOut"] | null;
            /**
             * Balances
             * @description The balance of the account in use on each connected broker (never added up).
             */
            balances?: components["schemas"]["BalanceOut"][];
            /**
             * Broker Problems
             * @description Brokers that stopped trying and wait for the owner (an e-mailed PIN, a refused login), with the reason.
             */
            broker_problems?: {
                [key: string]: string;
            };
            /**
             * Brokers
             * @description The brokers the running engine has (a login for each); empty when stopped.
             */
            brokers?: components["schemas"]["Broker"][];
            /**
             * Brokers Off
             * @description The brokers the owner switched off (decision D-81), engine running or not.
             */
            brokers_off?: components["schemas"]["Broker"][];
            /** Connections */
            connections: {
                [key: string]: components["schemas"]["ConnectionOut"];
            };
            controls: components["schemas"]["ControlsOut"];
            day: components["schemas"]["DayOut"] | null;
            engine: components["schemas"]["EngineStatus"];
            /** Environment */
            environment: string;
            /** Last Event At */
            last_event_at: string | null;
            /** Open Chains */
            open_chains: components["schemas"]["ChainOut"][];
            /** Open Trades */
            open_trades: components["schemas"]["TradeOut"][];
            /** Real Trading Allowed */
            real_trading_allowed: boolean;
            /** Version */
            version: string;
        };
        /** SpanOut */
        SpanOut: {
            /**
             * End
             * Format: date-time
             */
            end: string;
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /** SpreadOut */
        SpreadOut: {
            /** Count */
            count: number;
            /** Longest */
            longest: number;
            /** Mean */
            mean: number;
            /** Median */
            median: number;
            /** Q1 */
            q1: number;
            /** Q3 */
            q3: number;
        };
        /**
         * Strategy
         * @enum {string}
         */
        Strategy: "no_martingale" | "martingale" | "flip_every_loss" | "two_step_flip" | "growing_flip" | "custom";
        /**
         * StrategyResultOut
         * @description One run: a strategy, replayed one way (`opens`) on one period.
         */
        StrategyResultOut: {
            /**
             * Active S
             * @description Their seconds in all.
             * @default 0
             */
            active_s: number;
            /** Chains */
            chains: number;
            /** Custom Pattern */
            custom_pattern?: boolean[] | null;
            /** Days */
            days: components["schemas"]["app__api__schemas__backtests__DayOut"][];
            /** Equity */
            equity: components["schemas"]["app__api__schemas__backtests__EquityPointOut"][];
            /**
             * Exhausted
             * @description Chains that lost every step.
             */
            exhausted: number;
            /**
             * Index
             * @description Index into the setup's strategies (null before Phase 31).
             */
            index?: number | null;
            /** Largest Stake */
            largest_stake: string;
            /**
             * Longest Losing Run
             * @description Chains lost one after another, at most.
             */
            longest_losing_run: number;
            /** Max Steps */
            max_steps: number;
            /**
             * Most In Play
             * @description The most money in open trades at one moment.
             */
            most_in_play: string;
            /** Multipliers */
            multipliers: string[];
            /**
             * No Data Chains
             * @description Chains cut short for lack of price data.
             */
            no_data_chains: number;
            /**
             * No Data Rounds
             * @description Pairs not opened for lack of price data.
             */
            no_data_rounds: number;
            /** @default window */
            opens: components["schemas"]["OpenRule"];
            /** Pairs */
            pairs: number;
            /**
             * Period
             * @description 1, or 2: the period that judges the settings.
             * @default 1
             */
            period: number;
            /** Profit */
            profit: string;
            /**
             * Skipped Rounds
             * @description Candles with too many pairs open (every candle).
             */
            skipped_rounds: number;
            /**
             * Spans
             * @description Stretches in which pairs could open: windows, or trends.
             * @default 0
             */
            spans: number;
            /** Staked */
            staked: string;
            /**
             * Stops
             * @description How the windows ended: `window_ended`, ...
             */
            stops: {
                [key: string]: number;
            };
            strategy: components["schemas"]["Strategy"];
            /** Trades */
            trades: number;
            /** Trades Won */
            trades_won: number;
            /** Windows */
            windows: number;
            /**
             * Won At Step
             * @description Chains won at step 0, 1, 2 ...
             */
            won_at_step: number[];
            /**
             * Worst Drawdown
             * @description The deepest fall from a running-profit peak.
             */
            worst_drawdown: string;
            /** Worst Drawdown At */
            worst_drawdown_at: string | null;
        };
        /** StreaksOut */
        StreaksOut: {
            /**
             * Current
             * @description Wins in a row now (positive) or losses in a row (negative).
             */
            current: number;
            /** Longest Loss */
            longest_loss: number;
            /** Longest Win */
            longest_win: number;
        };
        /** SummaryOut */
        SummaryOut: {
            drawdown: components["schemas"]["DrawdownOut"];
            expectation: components["schemas"]["ExpectationOut"];
            filter: components["schemas"]["FilterOut"];
            /** First Day */
            first_day: string | null;
            /** Last Day */
            last_day: string | null;
            metrics: components["schemas"]["MetricsOut"];
            not_counted: components["schemas"]["NotCountedOut"];
            sample_guide: components["schemas"]["SampleGuideOut"];
            streaks: components["schemas"]["StreaksOut"];
        };
        /**
         * TelegramOut
         * @description A person's Telegram connection, for the Account page.
         */
        TelegramOut: {
            /**
             * Available
             * @description The bot is on, so Connect Telegram works.
             */
            available: boolean;
            /**
             * Blocked
             * @description Telegram refused the last message: they blocked the bot.
             */
            blocked: boolean;
            /** Bot Username */
            bot_username: string | null;
            /** Connected */
            connected: boolean;
            /** Telegram Username */
            telegram_username: string | null;
        };
        /** TelegramPasswordIn */
        TelegramPasswordIn: {
            /**
             * Password
             * @description Two-step verification.
             */
            password: string;
        };
        /**
         * TradeLatency
         * @description Milliseconds between the steps of the hot path (docs/ARCHITECTURE.md section 4). A field is
         *     null when the trade does not have both of its stamps (follow-ups have no Telegram message).
         */
        TradeLatency: {
            /** Decision To Order Ms */
            decision_to_order_ms: number | null;
            /** Order Ack Ms */
            order_ack_ms: number | null;
            /** Signal To Order Ms */
            signal_to_order_ms: number | null;
        };
        /** TradeOpenedMessage */
        TradeOpenedMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["TradeOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "trade.opened";
        };
        /** TradeOut */
        TradeOut: {
            account_type: components["schemas"]["AccountType"];
            /** Asset */
            asset: string;
            broker: components["schemas"]["Broker"];
            /** Broker Order Id */
            broker_order_id: string | null;
            /**
             * Chain Id
             * Format: uuid
             */
            chain_id: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            direction: components["schemas"]["Direction"];
            /** Duration S */
            duration_s: number;
            /** Error */
            error: string | null;
            /** Expires At */
            expires_at: string | null;
            /** Group Id */
            group_id: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            latency: components["schemas"]["TradeLatency"];
            /** Opened At */
            opened_at: string | null;
            /** Payout Pct */
            payout_pct: number | null;
            /** Profit */
            profit: string | null;
            /** Settled At */
            settled_at: string | null;
            /** Stake */
            stake: string;
            status: components["schemas"]["TradeStatus"];
            /** Step */
            step: number;
        };
        /** TradeSettledMessage */
        TradeSettledMessage: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            data: components["schemas"]["TradeOut"];
            /**
             * Seq
             * @description Number of the latest event this message includes.
             */
            seq: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "trade.settled";
        };
        /**
         * TradeStatus
         * @enum {string}
         */
        TradeStatus: "pending" | "open" | "won" | "lost" | "draw" | "failed" | "unknown";
        /** TrendOut */
        TrendOut: {
            /** Candles */
            candles: number;
            /** Close */
            close: number;
            /**
             * Direction
             * @enum {string}
             */
            direction: "up" | "down";
            /**
             * End
             * Format: date-time
             * @description Where the next consolidation starts (or a gap, the end).
             */
            end: string;
            /**
             * Ended
             * @enum {string}
             */
            ended: "consolidation" | "gap" | "end";
            /**
             * Move
             * @description How far the price went the breakout's way.
             */
            move: number;
            /**
             * Open
             * @description The breakout's close.
             */
            open: number;
            /**
             * Start
             * Format: date-time
             * @description The candle after the breakout.
             */
            start: string;
            /**
             * Stopped
             * Format: date-time
             * @description When its end was known.
             */
            stopped: string;
        };
        /** UserOut */
        UserOut: {
            role: components["schemas"]["UserRole"];
            /** Telegram Username */
            telegram_username?: string | null;
            /** Username */
            username: string;
        };
        /**
         * UserRole
         * @enum {string}
         */
        UserRole: "admin" | "user";
        /** WriterHealth */
        WriterHealth: {
            /** Dropped */
            dropped: number;
            /** Failed */
            failed: number;
            /** Queue Depth */
            queue_depth: number;
            /**
             * Retrying
             * @default false
             */
            retrying: boolean;
            /** Written */
            written: number;
        };
        /** DayOut */
        app__api__schemas__backtests__DayOut: {
            /** Chains */
            chains: number;
            /**
             * Day
             * Format: date
             */
            day: string;
            /**
             * Lost
             * @description Chains that lost every step.
             */
            lost: number;
            /** Profit */
            profit: string;
        };
        /** EquityPointOut */
        app__api__schemas__backtests__EquityPointOut: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            /**
             * Profit
             * @description The running profit when this result was known.
             */
            profit: string;
        };
        /** EquityPointOut */
        app__api__schemas__reports__EquityPointOut: {
            /** Cumulative */
            cumulative: string;
            /** Day */
            day: string;
            /** Profit */
            profit: string;
            /** Trades */
            trades: number;
        };
        /**
         * DayOut
         * @description The day the daily limits count, for the account in use.
         */
        app__api__schemas__risk__DayOut: {
            account_type: components["schemas"]["AccountType"];
            /**
             * By Broker
             * @description Net result since `since` per broker (`quotex`, `deriv`).
             */
            by_broker?: {
                [key: string]: string;
            };
            /**
             * Pnl
             * @description Net result since `since` on every broker added up; negative is a loss. Each broker's own figure is in `by_broker` (the daily limits count per broker).
             */
            pnl: string;
            /**
             * Since
             * Format: date-time
             */
            since: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    get_account_api_v1_account_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    set_account_api_v1_account_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AccountIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    set_real_trading_api_v1_account_real_trading_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RealTradingIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_telegram_api_v1_account_telegram_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TelegramOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    disconnect_telegram_api_v1_account_telegram_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TelegramOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    connect_telegram_api_v1_account_telegram_connect_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConnectOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    forgot_password_api_v1_auth_forgot_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ForgotIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ForgotOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    accept_invitation_api_v1_auth_invitation_accept_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AcceptIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    check_invitation_api_v1_auth_invitation_check_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LinkCheckIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkPreviewOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_api_v1_auth_login_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LoginIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    logout_api_v1_auth_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    change_password_api_v1_auth_password_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PasswordChangeIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    set_profile_api_v1_auth_profile_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProfileIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    check_reset_api_v1_auth_reset_check_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LinkCheckIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkPreviewOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    use_reset_api_v1_auth_reset_use_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ResetUseIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    setup_api_v1_auth_setup_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SetupIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UserOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_state_api_v1_auth_state_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AuthStateOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_backtests_api_v1_backtests_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    start_backtest_api_v1_backtests_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BacktestIn-Input"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_backtest_api_v1_backtests__backtest_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                backtest_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    delete_backtest_api_v1_backtests__backtest_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                backtest_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    cancel_backtest_api_v1_backtests__backtest_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                backtest_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_chains_api_v1_backtests__backtest_id__chains_get: {
        parameters: {
            query?: {
                strategy?: number | null;
                status?: components["schemas"]["ChainStatus"] | null;
                limit?: number;
                offset?: number;
            };
            header?: never;
            path: {
                backtest_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestChainsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_pairs_api_v1_backtests__backtest_id__pairs_get: {
        parameters: {
            query?: {
                run?: number;
            };
            header?: never;
            path: {
                backtest_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestPairsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    replay_stretch_api_v1_backtests__backtest_id__replay_get: {
        parameters: {
            query: {
                start: string;
                end: string;
                run?: number;
            };
            header?: never;
            path: {
                backtest_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestReplayOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_bot_api_v1_bot_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BotOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    put_bot_token_api_v1_bot_token_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BotTokenIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BotOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    delete_bot_token_api_v1_bot_token_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BotOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_brokers_api_v1_brokers_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrokersOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    set_broker_api_v1_brokers__broker__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                broker: components["schemas"]["Broker"];
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BrokerSwitchIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrokersOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_chains_api_v1_chains_get: {
        parameters: {
            query?: {
                group_id?: number | null;
                status?: components["schemas"]["ChainStatus"] | null;
                account_type?: components["schemas"]["AccountType"] | null;
                broker?: components["schemas"]["Broker"] | null;
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_ChainOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_chain_api_v1_chains__chain_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                chain_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ChainDetailOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    end_chain_api_v1_chains__chain_id__end_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                chain_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ChainControlOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    stop_after_current_api_v1_chains__chain_id__stop_after_current_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                chain_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ChainControlOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    assets_api_v1_deriv_assets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DerivAssetsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    check_api_v1_deriv_check_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DerivCheckIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DerivAccountOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_engine_state_api_v1_engine_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    restart_engine_api_v1_engine_restart_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    start_engine_api_v1_engine_start_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    stop_engine_api_v1_engine_stop_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_groups_api_v1_groups_get: {
        parameters: {
            query?: {
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_GroupOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    create_group_api_v1_groups_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GroupCreateIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_group_api_v1_groups__group_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    update_group_api_v1_groups__group_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GroupUpdateIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    delete_group_api_v1_groups__group_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    pause_group_api_v1_groups__group_id__pause_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    resume_group_api_v1_groups__group_id__resume_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_group_risk_api_v1_groups__group_id__risk_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupRiskLimitsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    set_group_risk_api_v1_groups__group_id__risk_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GroupRiskLimitsIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupRiskLimitsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    health_api_v1_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_history_api_v1_history_get: {
        parameters: {
            query?: {
                group_id?: number | null;
                account_type?: components["schemas"]["AccountType"] | null;
                broker?: components["schemas"]["Broker"] | null;
                outcome?: components["schemas"]["HistoryOutcome"] | null;
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_HistoryEntryOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    invite_api_v1_invitations_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InvitationIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkCreatedOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    engage_kill_switch_api_v1_kill_switch_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["KillSwitchIn"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ControlsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    release_kill_switch_api_v1_kill_switch_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ControlsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_links_api_v1_links_get: {
        parameters: {
            query?: {
                kind?: components["schemas"]["LinkKind"];
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinksOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    cancel_link_api_v1_links__link_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                link_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    candles_api_v1_market_candles_get: {
        parameters: {
            query: {
                asset: string;
                start: string;
                end: string;
                length?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandlesOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    patterns_api_v1_market_patterns_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PatternsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    scan_api_v1_market_scan_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ScanIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ScanOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_patterns_api_v1_patterns_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PatternOut"][];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    create_pattern_api_v1_patterns_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PatternIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PatternOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    update_pattern_api_v1_patterns__pattern_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                pattern_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PatternIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PatternOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    delete_pattern_api_v1_patterns__pattern_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                pattern_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_prices_api_v1_prices_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PricesOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    asset_names_api_v1_prices_assets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssetNamesOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_downloads_api_v1_prices_downloads_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DownloadsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    start_download_api_v1_prices_downloads_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DownloadIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DownloadOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    cancel_download_api_v1_prices_downloads__download_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                download_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DownloadOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    forget_prices_api_v1_prices__asset__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_status_api_v1_quotex_login_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuotexLoginOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_cancel_api_v1_quotex_login_cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuotexLoginOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_pin_api_v1_quotex_login_pin_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PinIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuotexLoginOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_start_api_v1_quotex_login_start_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuotexLoginOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    logout_api_v1_quotex_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuotexLoginOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_breakdown_api_v1_reports_breakdown_get: {
        parameters: {
            query: {
                by: components["schemas"]["BreakdownKind"];
                /** @description Demo and real are never mixed. */
                account_type?: components["schemas"]["AccountType"];
                /** @description Start of the range (inclusive), ISO time with a zone. */
                from?: string | null;
                /** @description End of the range (exclusive), ISO time with a zone. */
                to?: string | null;
                group_id?: number | null;
                /** @description Only the trades of this trading session. */
                session_id?: number | null;
                /** @description One broker's trades (Quotex unless chosen), or `all` to add every broker's together: their money is in different accounts. */
                broker?: "quotex" | "deriv" | "all";
                strategy?: components["schemas"]["Strategy"] | null;
                asset?: string | null;
                /** @description Your clock for hour of day, weekday and days: minutes from UTC (UTC-3 is -180). A fixed offset: daylight saving is not followed. */
                utc_offset_minutes?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BreakdownOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_depth_api_v1_reports_depth_get: {
        parameters: {
            query?: {
                /** @description Demo and real are never mixed. */
                account_type?: components["schemas"]["AccountType"];
                /** @description Start of the range (inclusive), ISO time with a zone. */
                from?: string | null;
                /** @description End of the range (exclusive), ISO time with a zone. */
                to?: string | null;
                group_id?: number | null;
                /** @description Only the trades of this trading session. */
                session_id?: number | null;
                /** @description One broker's trades (Quotex unless chosen), or `all` to add every broker's together: their money is in different accounts. */
                broker?: "quotex" | "deriv" | "all";
                strategy?: components["schemas"]["Strategy"] | null;
                asset?: string | null;
                /** @description Your clock for hour of day, weekday and days: minutes from UTC (UTC-3 is -180). A fixed offset: daylight saving is not followed. */
                utc_offset_minutes?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DepthOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_equity_api_v1_reports_equity_get: {
        parameters: {
            query?: {
                /** @description Demo and real are never mixed. */
                account_type?: components["schemas"]["AccountType"];
                /** @description Start of the range (inclusive), ISO time with a zone. */
                from?: string | null;
                /** @description End of the range (exclusive), ISO time with a zone. */
                to?: string | null;
                group_id?: number | null;
                /** @description Only the trades of this trading session. */
                session_id?: number | null;
                /** @description One broker's trades (Quotex unless chosen), or `all` to add every broker's together: their money is in different accounts. */
                broker?: "quotex" | "deriv" | "all";
                strategy?: components["schemas"]["Strategy"] | null;
                asset?: string | null;
                /** @description Your clock for hour of day, weekday and days: minutes from UTC (UTC-3 is -180). A fixed offset: daylight saving is not followed. */
                utc_offset_minutes?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EquityOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    export_breakdown_csv_api_v1_reports_export_breakdown_csv_get: {
        parameters: {
            query: {
                by: components["schemas"]["BreakdownKind"];
                delimiter?: components["schemas"]["Delimiter"];
                /** @description Demo and real are never mixed. */
                account_type?: components["schemas"]["AccountType"];
                /** @description Start of the range (inclusive), ISO time with a zone. */
                from?: string | null;
                /** @description End of the range (exclusive), ISO time with a zone. */
                to?: string | null;
                group_id?: number | null;
                /** @description Only the trades of this trading session. */
                session_id?: number | null;
                /** @description One broker's trades (Quotex unless chosen), or `all` to add every broker's together: their money is in different accounts. */
                broker?: "quotex" | "deriv" | "all";
                strategy?: components["schemas"]["Strategy"] | null;
                asset?: string | null;
                /** @description Your clock for hour of day, weekday and days: minutes from UTC (UTC-3 is -180). A fixed offset: daylight saving is not followed. */
                utc_offset_minutes?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description One row per group of trades. */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/csv": unknown;
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    export_trades_csv_api_v1_reports_export_trades_csv_get: {
        parameters: {
            query?: {
                /** @description `semicolon` for Excel in many locales. */
                delimiter?: components["schemas"]["Delimiter"];
                /** @description Demo and real are never mixed. */
                account_type?: components["schemas"]["AccountType"];
                /** @description Start of the range (inclusive), ISO time with a zone. */
                from?: string | null;
                /** @description End of the range (exclusive), ISO time with a zone. */
                to?: string | null;
                group_id?: number | null;
                /** @description Only the trades of this trading session. */
                session_id?: number | null;
                /** @description One broker's trades (Quotex unless chosen), or `all` to add every broker's together: their money is in different accounts. */
                broker?: "quotex" | "deriv" | "all";
                strategy?: components["schemas"]["Strategy"] | null;
                asset?: string | null;
                /** @description Your clock for hour of day, weekday and days: minutes from UTC (UTC-3 is -180). A fixed offset: daylight saving is not followed. */
                utc_offset_minutes?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description One row per trade. */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/csv": unknown;
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_summary_api_v1_reports_summary_get: {
        parameters: {
            query?: {
                /** @description Demo and real are never mixed. */
                account_type?: components["schemas"]["AccountType"];
                /** @description Start of the range (inclusive), ISO time with a zone. */
                from?: string | null;
                /** @description End of the range (exclusive), ISO time with a zone. */
                to?: string | null;
                group_id?: number | null;
                /** @description Only the trades of this trading session. */
                session_id?: number | null;
                /** @description One broker's trades (Quotex unless chosen), or `all` to add every broker's together: their money is in different accounts. */
                broker?: "quotex" | "deriv" | "all";
                strategy?: components["schemas"]["Strategy"] | null;
                asset?: string | null;
                /** @description Your clock for hour of day, weekday and days: minutes from UTC (UTC-3 is -180). A fixed offset: daylight saving is not followed. */
                utc_offset_minutes?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SummaryOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_risk_api_v1_risk_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RiskOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_risk_events_api_v1_risk_events_get: {
        parameters: {
            query?: {
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_RiskEventOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    set_risk_limits_api_v1_risk_limits_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RiskLimitsIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RiskLimitsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_secrets_api_v1_secrets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SecretsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    put_secret_api_v1_secrets__name__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SecretIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SecretItemOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    delete_secret_api_v1_secrets__name__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_sessions_api_v1_sessions_get: {
        parameters: {
            query?: {
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_SessionOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    create_session_api_v1_sessions_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SessionIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_runs_api_v1_sessions_runs_get: {
        parameters: {
            query?: {
                session_id?: number | null;
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_SessionRunOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_simulation_history_api_v1_sessions_simulations__simulation_id__history_get: {
        parameters: {
            query?: {
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path: {
                simulation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_SimulationEntryOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_session_api_v1_sessions__session_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    update_session_api_v1_sessions__session_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SessionIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    delete_session_api_v1_sessions__session_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    start_session_now_api_v1_sessions__session_id__start_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionRunOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    stop_session_api_v1_sessions__session_id__stop_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SessionRunOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_settings_api_v1_settings_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SettingsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    put_settings_api_v1_settings_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SettingsIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SettingsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_env_logins_api_v1_settings_env_logins_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EnvLoginsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    import_env_logins_api_v1_settings_env_logins_import_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EnvImportOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_signals_api_v1_signals_get: {
        parameters: {
            query?: {
                group_id?: number | null;
                status?: components["schemas"]["SignalStatus"] | null;
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_SignalOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_signal_api_v1_signals__signal_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                signal_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SignalOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_status_api_v1_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SnapshotOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_chats_api_v1_telegram_chats_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ChatsOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_status_api_v1_telegram_login_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginStatusOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_cancel_api_v1_telegram_login_cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginStatusOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_code_api_v1_telegram_login_code_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CodeIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginStatusOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_password_api_v1_telegram_login_password_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TelegramPasswordIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginStatusOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_resend_api_v1_telegram_login_resend_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginStatusOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    login_start_api_v1_telegram_login_start_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PhoneIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginStatusOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    logout_api_v1_telegram_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginStatusOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_trades_api_v1_trades_get: {
        parameters: {
            query?: {
                group_id?: number | null;
                account_type?: components["schemas"]["AccountType"] | null;
                broker?: components["schemas"]["Broker"] | null;
                status?: components["schemas"]["TradeStatus"] | null;
                /** @description Rows per page. */
                limit?: number;
                /** @description Rows to skip. */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page_TradeOut_"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    get_trade_api_v1_trades__trade_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                trade_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TradeOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    list_people_api_v1_users_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PeopleOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    dismiss_request_api_v1_users_requests__request_id__dismiss_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                request_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    deactivate_api_v1_users__user_id__deactivate_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PersonOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    reactivate_api_v1_users__user_id__reactivate_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PersonOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    make_reset_link_api_v1_users__user_id__reset_link_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["ResetLinkIn"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkCreatedOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    send_reset_link_api_v1_users__user_id__reset_link_send_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["ResetLinkIn"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SendResetOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
    sign_out_api_v1_users__user_id__sign_out_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PersonOut"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorBody"];
                };
            };
        };
    };
}
