import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { Repo } from '../../core/models';

@Component({
  selector: 'app-repos',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="mx-auto" style="max-width: 52rem;">
      <h2 class="h5 fw-semibold mb-3">Repositorios fuente</h2>

      <form (ngSubmit)="add()" class="card card-body p-3 mb-3">
        <div class="row g-2 align-items-end">
          <div class="col-md-3">
            <label class="form-label small text-muted">Nombre</label>
            <input [(ngModel)]="name" name="name" class="form-control form-control-sm" />
          </div>
          <div class="col-md-5">
            <label class="form-label small text-muted">URL</label>
            <input [(ngModel)]="url" name="url" placeholder="https://..." class="form-control form-control-sm" />
          </div>
          <div class="col-md-2">
            <label class="form-label small text-muted">Usuario</label>
            <input [(ngModel)]="username" name="username" class="form-control form-control-sm" />
          </div>
          <div class="col-md-2">
            <label class="form-label small text-muted">Token</label>
            <input [(ngModel)]="credential" name="credential" type="password" class="form-control form-control-sm" />
          </div>
          <div class="col-auto">
            <button type="submit" class="btn btn-primary btn-sm">Añadir</button>
          </div>
        </div>
      </form>

      <div class="table-responsive card">
        <table class="table table-sm align-middle mb-0">
          <thead>
            <tr class="text-muted small">
              <th>Nombre</th>
              <th>URL</th>
              <th>Último sync</th>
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
                <button (click)="remove(r.id)" class="btn btn-link btn-sm text-danger p-0">Eliminar</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  `,
})
export class ReposComponent implements OnInit {
  repos: Repo[] = [];
  name = '';
  url = '';
  username = '';
  credential = '';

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

  remove(id: number): void {
    this.api.deleteRepo(id).subscribe(() => this.load());
  }

  sync(id: number): void {
    this.api.syncRepo(id).subscribe(() => this.load());
  }
}
