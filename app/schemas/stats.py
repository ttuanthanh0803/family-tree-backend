from pydantic import BaseModel


class GenerationStat(BaseModel):
    gen: int
    count: int


class StatsResponse(BaseModel):
    total: int
    male: int
    female: int
    other: int
    deceased: int
    living: int
    daughters_in_law: int
    sons_in_law: int
    first_born: int
    generation_breakdown: list[GenerationStat]
