import anyio
import pytest

from bnm_open_data_mcp import bnm, catalogue, metadata

pytestmark = [pytest.mark.anyio, pytest.mark.full]


async def test_every_dataset_reads_and_explains():
    rows = await catalogue.load()
    assert len(rows) >= 215
    failed = {}
    limiter = anyio.CapacityLimiter(4)

    async def read(slug):
        async with limiter:
            try:
                result = await bnm.read_dataset(slug, limit=1)
            except Exception as e:
                failed[slug] = f"{type(e).__name__}: {e}"
                return
            try:
                await metadata.explain(slug)
            except Exception as e:
                failed[slug] = f"explain: {type(e).__name__}: {e}"
                return
        if result["returned_rows"] < 1:
            failed[slug] = "no rows"

    async with anyio.create_task_group() as tg:
        for row in rows:
            tg.start_soon(read, row["data-id"])

    assert not failed, f"{len(failed)} of {len(rows)} datasets failed:\n" + "\n".join(
        f"{slug}: {why}" for slug, why in sorted(failed.items())
    )
