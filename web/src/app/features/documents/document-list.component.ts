import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { DocumentSummary } from '../../core/models';

@Component({
  selector: 'app-document-list',
  standalone: true,
  imports: [CommonModule, RouterLink],
  template: `
    <div class="h-100 overflow-auto p-4 bg-light">
      <div class="mx-auto" style="max-width: 56rem;">
        <h1 class="h4 fw-bold mb-4">Documentos a debate</h1>
        <div *ngIf="loading" class="text-muted small">Cargando...</div>
        <div *ngIf="!loading && documents.length === 0" class="text-muted small">
          No hay documentos disponibles.
        </div>
        <div class="list-group">
          <a
            *ngFor="let d of documents"
            [routerLink]="['/documents', d.id]"
            class="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
          >
            <span class="fw-semibold">{{ d.title }}</span>
            <span class="small" [class.text-danger]="d.debate_closed">
              {{
                d.debate_closed
                  ? 'Cerrado'
                  : d.deadline
                    ? 'Cierre: ' + (d.deadline | date: 'shortDate')
                    : 'Sin fecha límite'
              }}
            </span>
          </a>
        </div>
      </div>
    </div>
  `,
})
export class DocumentListComponent implements OnInit {
  documents: DocumentSummary[] = [];
  loading = true;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.api.listDocuments().subscribe({
      next: (docs) => {
        this.documents = docs;
        this.loading = false;
      },
      error: () => (this.loading = false),
    });
  }
}
