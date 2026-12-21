from pydantic import BaseModel


class Chunk(BaseModel):
    content: str
    chunk_index: int
    word_count: int