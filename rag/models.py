
from django.db import models


class RAGChunk(models.Model):

    chunk_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True
    )

    document_id = models.PositiveIntegerField(db_index=True)

    text = models.TextField()

    metadata = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['document_id', 'id']

    def __str__(self):
        return self.chunk_id
