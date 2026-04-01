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
    daughtersInLaw: int
    sonsInLaw: int
    firstBorn: int
    generationBreakdown: list[GenerationStat]
