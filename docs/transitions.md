# Таблица переходов (вариант 20 — Заказ на печать)

| № | Текущее состояние | Действие | Роль | Условие | Новое состояние |
|---|---|---|---|---|---|
| 1 | draft | register | system | заполнены title, quantity, format, amount | awaiting_prepayment |
| 2 | draft | cancel | client | — | cancelled |
| 3 | awaiting_prepayment | check_payment | system | prepayment_received = true | on_manager_review |
| 4 | awaiting_prepayment | expire | system | срок 2 дня истёк | expired |
| 5 | awaiting_prepayment | cancel | client | — | cancelled |
| 6 | on_manager_review | manager_approve | manager | amount <= manager_limit | on_prepress |
| 7 | on_manager_review | send_to_revision | manager | — | on_revision |
| 8 | on_manager_review | cancel | client | — | cancelled |
| 9 | on_revision | resubmit | client | заполнены обязательные поля | on_manager_review |
| 10 | on_revision | cancel | client | — | cancelled |
| 11 | on_prepress | prepress_accept | prepress | format in {A4,A3,A3+} и quantity <= 10000 | on_production |
| 12 | on_prepress | send_to_revision | prepress | format не поддержан или quantity > 10000 | on_revision |
| 13 | on_production | complete_qc | production | qc_done = true | on_production |
| 14 | on_production | complete_pack | production | pack_done = true | on_production |
| 15 | on_production | finalize | system | qc_done и pack_done | done |
