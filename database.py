import os
import asyncpg


class Database:
    def __init__(self):
        self.pool = None

    async def connect(self):
        if self.pool is None:
            url = os.getenv("DATABASE_URL")
            if not url:
                raise RuntimeError("DATABASE_URL is missing!")

            self.pool = await asyncpg.create_pool(
                dsn=url,
                min_size=1,
                max_size=5
            )

    async def close(self):
        if self.pool:
            await self.pool.close()
            self.pool = None

    def _check(self):
        if self.pool is None:
            raise RuntimeError("Database is not connected!")

    # --------------------------------------------------
    # BIRTHDAY STORAGE
    # --------------------------------------------------

    async def ensure_birthday_table(self):
        self._check()

        await self.pool.execute("""
            CREATE TABLE IF NOT EXISTS user_birthdays (
                server_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                birthday_month SMALLINT NOT NULL
                    CHECK (birthday_month BETWEEN 1 AND 12),
                birthday_day SMALLINT NOT NULL
                    CHECK (birthday_day BETWEEN 1 AND 31),
                last_announced_year INTEGER,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW(),
                PRIMARY KEY (server_id, user_id)
            )
        """)

    async def save_birthday(self, server_id, user_id, month, day):
        self._check()

        await self.pool.execute("""
            INSERT INTO user_birthdays (
                server_id,
                user_id,
                birthday_month,
                birthday_day
            )
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (server_id, user_id)
            DO UPDATE SET
                last_announced_year = CASE
                    WHEN user_birthdays.birthday_month
                        IS DISTINCT FROM EXCLUDED.birthday_month
                    OR user_birthdays.birthday_day
                        IS DISTINCT FROM EXCLUDED.birthday_day
                    THEN NULL
                    ELSE user_birthdays.last_announced_year
                END,
                birthday_month = EXCLUDED.birthday_month,
                birthday_day = EXCLUDED.birthday_day,
                updated_at = NOW()
        """, server_id, user_id, month, day)

    async def get_birthdays_for_day(
        self, month, day, year, include_feb29=False
    ):
        self._check()

        return await self.pool.fetch("""
            SELECT server_id, user_id
            FROM user_birthdays
            WHERE (
                (birthday_month = $1 AND birthday_day = $2)
                OR (
                    $4::BOOLEAN
                    AND birthday_month = 2
                    AND birthday_day = 29
                )
            )
            AND (
                last_announced_year IS NULL
                OR last_announced_year < $3
            )
        """, month, day, year, include_feb29)

    async def mark_birthday_announced(self, server_id, user_id, year):
        self._check()

        await self.pool.execute("""
            UPDATE user_birthdays
            SET last_announced_year = $3,
                updated_at = NOW()
            WHERE server_id = $1
              AND user_id = $2
        """, server_id, user_id, year)

    # --------------------------------------------------
    # EXISTING USER ACCOUNTS
    # --------------------------------------------------

    async def get_account(self, server_id, user_id):
        self._check()

        await self.pool.execute("""
            INSERT INTO user_accounts (server_id, user_id)
            VALUES ($1, $2)
            ON CONFLICT DO NOTHING
        """, server_id, user_id)

        return await self.pool.fetchrow("""
            SELECT points, balance
            FROM user_accounts
            WHERE server_id = $1 AND user_id = $2
        """, server_id, user_id)

    async def add_points(self, server_id, user_id, amount):
        self._check()

        if amount > 0:
            row = await self.pool.fetchrow("""
                INSERT INTO user_accounts (server_id, user_id, points)
                VALUES ($1, $2, $3)
                ON CONFLICT (server_id, user_id)
                DO UPDATE SET
                    points = user_accounts.points + EXCLUDED.points,
                    updated_at = NOW()
                RETURNING points
            """, server_id, user_id, amount)
        else:
            row = await self.pool.fetchrow("""
                UPDATE user_accounts
                SET points = points + $3, updated_at = NOW()
                WHERE server_id = $1
                AND user_id = $2
                AND points >= -$3
                RETURNING points
            """, server_id, user_id, amount)

        if row is None:
            raise ValueError("Not enough points!")

        return row["points"]

    async def add_balance(self, server_id, user_id, amount):
        self._check()

        if amount > 0:
            row = await self.pool.fetchrow("""
                INSERT INTO user_accounts (server_id, user_id, balance)
                VALUES ($1, $2, $3)
                ON CONFLICT (server_id, user_id)
                DO UPDATE SET
                    balance = user_accounts.balance + EXCLUDED.balance,
                    updated_at = NOW()
                RETURNING balance
            """, server_id, user_id, amount)
        else:
            row = await self.pool.fetchrow("""
                UPDATE user_accounts
                SET balance = balance + $3, updated_at = NOW()
                WHERE server_id = $1
                AND user_id = $2
                AND balance >= -$3
                RETURNING balance
            """, server_id, user_id, amount)

        if row is None:
            raise ValueError("Not enough balance!")

        return row["balance"]

    async def increment_user_counter(
        self, server_id, user_id, counter_name, amount=1
    ):
        self._check()

        row = await self.pool.fetchrow("""
            INSERT INTO user_counters
                (server_id, user_id, counter_name, counter_value)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (server_id, user_id, counter_name)
            DO UPDATE SET
                counter_value = user_counters.counter_value + EXCLUDED.counter_value,
                updated_at = NOW()
            RETURNING counter_value
        """, server_id, user_id, counter_name, amount)

        return row["counter_value"]

    async def increment_server_counter(
        self, server_id, counter_name, amount=1
    ):
        self._check()

        row = await self.pool.fetchrow("""
            INSERT INTO server_counters
                (server_id, counter_name, counter_value)
            VALUES ($1, $2, $3)
            ON CONFLICT (server_id, counter_name)
            DO UPDATE SET
                counter_value = server_counters.counter_value + EXCLUDED.counter_value,
                updated_at = NOW()
            RETURNING counter_value
        """, server_id, counter_name, amount)

        return row["counter_value"]


database = Database()
