import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { DocumentSummary, Group, Repo } from '../../core/models';

@Component({
  selector: 'app-admin-documents',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="mx-auto" style="max-width: 62rem;">
      <h2 class="h5 fw-semibold mb-3">Documentos</h2>

      <form (ngSubmit)="upload()" class="card card-body p-3 mb-3">
        <h3 class="h6 fw-medium">Subir archivo .md</h3>
        <div class="d-flex gap-2 align-items-center">
          <input [(ngModel)]="uploadTitle" name="uploadTitle" placeholder="Título" class="form-control form-control-sm flex-grow-1" />
          <input type="file" accept=".md,.markdown,text/markdown" (change)="onFileChange($event)" class="form-control form-control-sm" style="max-width: 18rem;" />
          <button type="submit" [disabled]="!file" class="btn btn-primary btn-sm flex-shrink-0">Subir</button>
        </div>
      </form>

      <form (ngSubmit)="createFromRepo()" class="card card-body p-3 mb-3">
        <h3 class="h6 fw-medium">Crear desde repositorio</h3>
        <div class="d-flex gap-2 align-items-center">
          <select [(ngModel)]="fromRepoId" name="fromRepoId" class="form-select form-select-sm" style="max-width: 14rem;">
            <option [ngValue]="null">Selecciona un repo...</option>
            <option *ngFor="let r of repos" [ngValue]="r.id">{{ r.name }}</option>
          </select>
          <input [(ngModel)]="sourcePath" name="sourcePath" placeholder="Ruta del archivo (p.ej. spec-driven.md)" class="form-control form-control-sm flex-grow-1" />
          <input [(ngModel)]="fromRepoTitle" name="fromRepoTitle" placeholder="Título (opcional)" class="form-control form-control-sm" />
          <button type="submit" [disabled]="fromRepoId === null || !sourcePath.trim()" class="btn btn-primary btn-sm flex-shrink-0">
            Crear
          </button>
        </div>
      </form>

      <div class="table-responsive card">
        <table class="table table-sm align-middle mb-0">
          <thead>
            <tr class="text-muted small">
              <th>Título</th>
              <th>Grupo</th>
              <th>Cierre</th>
              <th>Asignar</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let d of documents">
              <td>
                <div>{{ d.title }}</div>
                <div class="text-muted small">{{ d.source_type }}</div>
              </td>
              <td>{{ groupName(d.group_id) }}</td>
              <td>
                <div>{{ d.deadline ? (d.deadline | date: 'short') : '—' }}</div>
                <span *ngIf="d.debate_closed" class="badge text-bg-danger">Cerrado</span>
              </td>
              <td>
                <div class="d-flex gap-1 align-items-center">
                  <select [(ngModel)]="assignGroup[d.id]" class="form-select form-select-sm">
                    <option value="">Sin grupo</option>
                    <option *ngFor="let g of groups" [value]="g.id">{{ g.name }}</option>
                  </select>
                  <input [(ngModel)]="assignDeadline[d.id]" type="datetime-local" class="form-control form-control-sm" />
                  <button (click)="assign(d.id)" class="btn btn-outline-secondary btn-sm">Asignar</button>
                </div>
              </td>
              <td class="text-end text-nowrap">
                <button *ngIf="!d.debate_closed" (click)="close(d.id)" class="btn btn-link btn-sm text-primary p-0 me-2">Cerrar</button>
                <button (click)="remove(d.id)" class="btn btn-link btn-sm text-danger p-0">Eliminar</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  `,
})
export class AdminDocumentsComponent implements OnInit {
  documents: DocumentSummary[] = [];
  groups: Group[] = [];
  repos: Repo[] = [];

  uploadTitle = '';
  file: File | null = null;

  fromRepoId: number | null = null;
  sourcePath = '';
  fromRepoTitle = '';

  assignGroup: { [id: number]: string } = {};
  assignDeadline: { [id: number]: string } = {};

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.loadDocs();
    this.api.listGroups().subscribe((g) => (this.groups = g));
    this.api.listRepos().subscribe((r) => (this.repos = r));
  }

  loadDocs(): void {
    this.api.listDocuments().subscribe((d) => (this.documents = d));
  }

  onFileChange(event: Event): void {
    const input = event.target as HTMLInputElement;
    this.file = input.files && input.files.length ? input.files[0] : null;
  }

  upload(): void {
    if (!this.file) return;
    this.api.uploadDocument(this.uploadTitle.trim() || this.file.name, this.file).subscribe(() => {
      this.uploadTitle = '';
      this.file = null;
      this.loadDocs();
    });
  }

  createFromRepo(): void {
    if (this.fromRepoId === null || !this.sourcePath.trim()) return;
    this.api
      .createDocumentFromRepo(this.fromRepoId, this.sourcePath.trim(), this.fromRepoTitle.trim() || undefined)
      .subscribe(() => {
        this.sourcePath = '';
        this.fromRepoTitle = '';
        this.loadDocs();
      });
  }

  assign(id: number): void {
    const g = this.assignGroup[id];
    const groupId = g ? Number(g) : null;
    const d = this.assignDeadline[id];
    const deadline = d ? new Date(d).toISOString() : null;
    this.api.assignDocument(id, groupId, deadline).subscribe(() => this.loadDocs());
  }

  close(id: number): void {
    this.api.closeDocument(id).subscribe(() => this.loadDocs());
  }

  remove(id: number): void {
    this.api.deleteDocument(id).subscribe(() => this.loadDocs());
  }

  groupName(id: number | null): string {
    if (id === null) return '—';
    const g = this.groups.find((x) => x.id === id);
    return g ? g.name : String(id);
  }
}
