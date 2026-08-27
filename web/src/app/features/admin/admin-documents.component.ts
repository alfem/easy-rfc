import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { DocumentSummary, Group, Repo } from '../../core/models';
import { ConfirmModalComponent } from '../../shared/confirm-modal.component';

@Component({
  selector: 'app-admin-documents',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfirmModalComponent],
  template: `
    <div class="mx-auto" style="max-width: 74rem;">
      <h2 class="h5 fw-semibold mb-3">Documents</h2>

      <form (ngSubmit)="upload()" class="card card-body p-3 mb-3">
        <h3 class="h6 fw-medium">Upload .md file</h3>
        <div class="d-flex gap-2 align-items-center">
          <input [(ngModel)]="uploadTitle" name="uploadTitle" placeholder="Title" class="form-control form-control-sm flex-grow-1" />
          <input type="file" accept=".md,.markdown,text/markdown" (change)="onFileChange($event)" class="form-control form-control-sm" style="max-width: 18rem;" />
          <button type="submit" [disabled]="!file" class="btn btn-primary btn-sm flex-shrink-0">Upload</button>
        </div>
      </form>

      <form (ngSubmit)="createFromRepo()" class="card card-body p-3 mb-3">
        <h3 class="h6 fw-medium">Create from repository</h3>
        <div class="d-flex gap-2 align-items-center">
          <select [(ngModel)]="fromRepoId" name="fromRepoId" class="form-select form-select-sm" style="max-width: 14rem;">
            <option [ngValue]="null">Select a repository...</option>
            <option *ngFor="let r of repos" [ngValue]="r.id">{{ r.name }}</option>
          </select>
          <input [(ngModel)]="sourcePath" name="sourcePath" placeholder="File path (e.g. spec-driven.md)" class="form-control form-control-sm flex-grow-1" />
          <input [(ngModel)]="fromRepoTitle" name="fromRepoTitle" placeholder="Title (optional)" class="form-control form-control-sm" />
          <button type="submit" [disabled]="fromRepoId === null || !sourcePath.trim()" class="btn btn-primary btn-sm flex-shrink-0">
            Create
          </button>
        </div>
      </form>

      <div class="table-responsive card">
        <table class="table table-sm align-middle mb-0">
          <thead>
            <tr class="text-muted small">
              <th style="min-width: 14rem;">Title</th>
              <th style="min-width: 11rem;">Group</th>
              <th style="min-width: 14rem;">Deadline</th>
              <th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let d of documents">
              <td>
                <div>{{ d.title }}</div>
                <div class="text-muted small">{{ d.source_type }}</div>
              </td>
              <td>
                <select [ngModel]="assignGroup[d.id]" (ngModelChange)="assignGroup[d.id] = $event; onChange(d.id)" class="form-select form-select-sm">
                  <option value="">No group</option>
                  <option *ngFor="let g of groups" [value]="g.id">{{ g.name }}</option>
                </select>
              </td>
              <td>
                <input [ngModel]="assignDeadline[d.id]" (ngModelChange)="assignDeadline[d.id] = $event; onChange(d.id)" type="date" class="form-control form-control-sm" />
              </td>
              <td class="text-end text-nowrap">
                <button *ngIf="isDirty(d.id)" (click)="save(d.id)" class="btn btn-sm btn-primary me-1">Save changes</button>
                <button *ngIf="!d.debate_closed" (click)="close(d.id)" class="btn btn-sm btn-outline-secondary me-1">Close</button>
                <button *ngIf="d.debate_closed" (click)="reopen(d.id)" class="btn btn-sm btn-outline-success me-1">Reopen</button>
                <button (click)="deleteTarget = d" class="btn btn-sm btn-outline-danger">Delete</button>
              </td>
            </tr>
            <tr *ngIf="documents.length === 0">
              <td colspan="4" class="text-muted small">No documents.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <app-confirm-modal
        *ngIf="deleteTarget"
        title="Delete document"
        [message]="'Delete «' + deleteTarget.title + '»? This cannot be undone.'"
        (confirmed)="confirmDelete()"
        (cancelled)="deleteTarget = null"
      ></app-confirm-modal>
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
  dirty = new Set<number>();
  deleteTarget: DocumentSummary | null = null;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.loadDocs();
    this.api.listGroups().subscribe((g) => (this.groups = g));
    this.api.listRepos().subscribe((r) => (this.repos = r));
  }

  loadDocs(): void {
    this.api.listDocuments().subscribe((docs) => {
      this.documents = docs;
      for (const d of docs) {
        this.assignGroup[d.id] = d.group_id === null ? '' : String(d.group_id);
        this.assignDeadline[d.id] = this.toLocalInput(d.deadline);
      }
      this.dirty = new Set();
    });
  }

  /** Converts the backend ISO date to the date input format (YYYY-MM-DD). */
  private toLocalInput(iso: string | null): string {
    if (!iso) return '';
    return iso.slice(0, 10);
  }

  onChange(id: number): void {
    this.dirty.add(id);
  }

  isDirty(id: number): boolean {
    return this.dirty.has(id);
  }

  save(id: number): void {
    const g = this.assignGroup[id];
    const groupId = g ? Number(g) : null;
    // The date is sent at midnight (the backend stores a datetime).
    const deadline = this.assignDeadline[id] ? this.assignDeadline[id] + 'T00:00' : null;
    this.api.assignDocument(id, groupId, deadline).subscribe({
      next: () => this.loadDocs(),
      error: (err) => console.error('Error saving', err),
    });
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

  close(id: number): void {
    this.api.closeDocument(id).subscribe(() => this.loadDocs());
  }

  reopen(id: number): void {
    this.api.reopenDocument(id).subscribe(() => this.loadDocs());
  }

  confirmDelete(): void {
    const target = this.deleteTarget;
    if (!target) return;
    this.api.deleteDocument(target.id).subscribe(() => {
      this.deleteTarget = null;
      this.loadDocs();
    });
  }
}
