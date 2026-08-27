import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { Repo } from '../../core/models';
import { ConfirmModalComponent } from '../../shared/confirm-modal.component';

@Component({
  selector: 'app-repos',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfirmModalComponent],
  template: `
    <div class="mx-auto" style="max-width: 52rem;">
      <h2 class="h5 fw-semibold mb-3">Source repositories</h2>

      <form (ngSubmit)="add()" class="card card-body p-3 mb-3">
        <div class="row g-2 align-items-end">
          <div class="col-md-3">
            <label class="form-label small text-muted">Name</label>
            <input [(ngModel)]="name" name="name" class="form-control form-control-sm" />
          </div>
          <div class="col-md-5">
            <label class="form-label small text-muted">URL</label>
            <input [(ngModel)]="url" name="url" placeholder="https://..." class="form-control form-control-sm" />
          </div>
          <div class="col-md-2">
            <label class="form-label small text-muted">Username</label>
            <input [(ngModel)]="username" name="username" class="form-control form-control-sm" />
          </div>
          <div class="col-md-2">
            <label class="form-label small text-muted">Token</label>
            <input [(ngModel)]="credential" name="credential" type="password" class="form-control form-control-sm" />
          </div>
          <div class="col-auto">
            <button type="submit" class="btn btn-primary btn-sm">Add</button>
          </div>
        </div>
      </form>

      <div class="table-responsive card">
        <table class="table table-sm align-middle mb-0">
          <thead>
            <tr class="text-muted small">
              <th>Name</th>
              <th>URL</th>
              <th>Last sync</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let r of repos">
              <td>{{ r.name }}</td>
              <td class="text-muted">{{ r.url }}</td>
              <td>{{ r.last_synced_at ? (r.last_synced_at | date: 'short') : '—' }}</td>
              <td class="text-end">
                <button (click)="sync(r.id)" class="btn btn-link btn-sm text-primary p-0 me-2">Sync</button>
                <button (click)="deleteTarget = r" class="btn btn-link btn-sm text-danger p-0">Delete</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <app-confirm-modal
        *ngIf="deleteTarget"
        title="Delete repository"
        [message]="'Delete «' + deleteTarget.name + '»? This cannot be undone.'"
        (confirmed)="confirmDelete()"
        (cancelled)="deleteTarget = null"
      ></app-confirm-modal>
    </div>
  `,
})
export class ReposComponent implements OnInit {
  repos: Repo[] = [];
  name = '';
  url = '';
  username = '';
  credential = '';
  deleteTarget: Repo | null = null;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.api.listRepos().subscribe((r) => (this.repos = r));
  }

  add(): void {
    if (!this.name.trim() || !this.url.trim()) return;
    this.api
      .createRepo({
        name: this.name.trim(),
        url: this.url.trim(),
        username: this.username.trim(),
        credential: this.credential.trim(),
      })
      .subscribe(() => {
        this.name = this.url = this.username = this.credential = '';
        this.load();
      });
  }

  confirmDelete(): void {
    const target = this.deleteTarget;
    if (!target) return;
    this.api.deleteRepo(target.id).subscribe(() => {
      this.deleteTarget = null;
      this.load();
    });
  }

  sync(id: number): void {
    this.api.syncRepo(id).subscribe(() => this.load());
  }
}
