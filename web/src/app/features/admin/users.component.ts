import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { User } from '../../core/models';

@Component({
  selector: 'app-users',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="mx-auto" style="max-width: 52rem;">
      <h2 class="h5 fw-semibold mb-3">Usuarios</h2>

      <form (ngSubmit)="add()" class="card card-body p-3 mb-3" autocomplete="off">
        <div class="row g-2 align-items-end">
          <div class="col">
            <label class="form-label small text-muted">Usuario</label>
            <input
              [(ngModel)]="username"
              name="username"
              autocomplete="off"
              class="form-control form-control-sm"
            />
          </div>
          <div class="col">
            <label class="form-label small text-muted">Email</label>
            <input
              [(ngModel)]="email"
              name="email"
              autocomplete="off"
              class="form-control form-control-sm"
            />
          </div>
          <div class="col">
            <label class="form-label small text-muted">Tipo</label>
            <select [(ngModel)]="source" name="source" class="form-select form-select-sm">
              <option value="local">Local</option>
              <option value="ldap">LDAP</option>
            </select>
          </div>
          <div class="col" *ngIf="source === 'local'">
            <label class="form-label small text-muted">Contraseña</label>
            <input
              [(ngModel)]="password"
              name="password"
              type="password"
              autocomplete="new-password"
              class="form-control form-control-sm"
            />
          </div>
          <div class="col-auto">
            <div class="form-check mb-2">
              <input
                class="form-check-input"
                type="checkbox"
                [(ngModel)]="isAdmin"
                name="isAdmin"
                id="isAdmin"
              />
              <label class="form-check-label small" for="isAdmin">Admin</label>
            </div>
          </div>
          <div class="col-auto">
            <button type="submit" class="btn btn-primary btn-sm">Añadir</button>
          </div>
        </div>
        <div class="form-text small" *ngIf="source === 'ldap'">
          El usuario se validará contra LDAP. Solo los usuarios dados de alta podrán entrar.
        </div>
      </form>

      <div class="table-responsive card">
        <table class="table table-sm align-middle mb-0">
          <thead>
            <tr class="text-muted small">
              <th>Usuario</th>
              <th>Email</th>
              <th>Tipo</th>
              <th>Rol</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr *ngFor="let u of users">
              <td>{{ u.username }}</td>
              <td>{{ u.email }}</td>
              <td>{{ u.source === 'ldap' ? 'LDAP' : 'Local' }}</td>
              <td>{{ u.is_admin ? 'Admin' : 'Usuario' }}</td>
              <td class="text-end">
                <button (click)="remove(u.id)" class="btn btn-link btn-sm text-danger p-0">Eliminar</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  `,
})
export class UsersComponent implements OnInit {
  users: User[] = [];
  username = '';
  email = '';
  password = '';
  source = 'local';
  isAdmin = false;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.api.listUsers().subscribe((u) => (this.users = u));
  }

  add(): void {
    if (!this.username.trim()) return;
    if (this.source === 'local' && !this.password) return;
    this.api
      .createUser({
        username: this.username.trim(),
        email: this.email.trim(),
        password: this.password,
        is_admin: this.isAdmin,
        source: this.source,
      })
      .subscribe(() => {
        this.username = this.email = this.password = '';
        this.source = 'local';
        this.isAdmin = false;
        this.load();
      });
  }

  remove(id: number): void {
    this.api.deleteUser(id).subscribe(() => this.load());
  }
}
