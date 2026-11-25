"""Cache em memória das agências por município.

A base do Banco Central muda no máximo uma vez por dia, e numa ligação a pessoa pode consultar
vários CEPs da mesma cidade. Falhas não são guardadas: a próxima consulta tenta de novo.
"""

import time
from collections.abc import Callable

from agente_voz.domain.branches import Branch
from agente_voz.domain.ports import BranchDirectory


class CachedBranchDirectory:
    def __init__(
        self,
        inner: BranchDirectory,
        ttl_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._inner = inner
        self._ttl = ttl_seconds
        self._clock = clock
        self._entries: dict[str, tuple[float, list[Branch]]] = {}

    async def branches_in(self, ibge_code: str) -> list[Branch]:
        now = self._clock()
        cached = self._entries.get(ibge_code)
        if cached is not None and now - cached[0] < self._ttl:
            return list(cached[1])
        branches = await self._inner.branches_in(ibge_code)
        self._entries[ibge_code] = (now, list(branches))
        return branches
