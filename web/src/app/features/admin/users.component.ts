import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { Group, User } from '../../core/models';
import { ConfirmModalComponent } from '../../shared/confirm-modal.component';

@Component({
  selector: 'app-users',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfirmModalComponent],
  template: `
    <div class="mx-auto" style="max-width: 62rem;">
      <h2 class="h5 fw-semibold mb-3">Users</h2>

      <form (ngSubmit)="add()" class="card card-body p-3 mb-3" autocomplete="off">
        <div class="row g-2 align-items-end">
          <div class="col">
            <label class="form-label small text-muted">Username</label>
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
            <label class="form-label small text-muted">Type</label>
            <select [(ngModel)]="source" name="source" class="form-select form-select-sm">
              <option value="local">Local</option>
              <option value="ldap">LDAP</option>
            </select>
          </div>
          <div class="col" *ngIf="source === 'local'">
            <label class="form-label small text-muted">Password</label>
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
            <button type="submit" class="btn btn-primary btn-sm">Add</button>
          </div>
        </div>
        <div class="form-text small" *ngIf="source === 'ldap'">
          The user will be validated against LDAP. Only registered users can sign in.
        </div>
      </form>

      <div class="card">
        <div class="p-3 border-bottom">
          <input
            [(ngModel)]="search"
            name="search"
            placeholder="Search by username or email..."
            class="form-control form-control-sm"
            style="max-width: 20rem;"
          />
        </div>
        <div class="table-responsive">
          <table class="table table-sm align-middle mb-0">
            <thead>
              <tr class="text-muted small">
                <th>Username</th>
                <th>Email</th>
                <th>Type</th>
                <th>Role</th>
                <th>Groups</th>
                <th class="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr *ngFor="let u of filteredUsers()">
                <td>{{ u.username }}</td>
                <td>{{ u.email }}</td>
                <td>{{ u.source === 'ldap' ? 'LDAP' : 'Local' }}</td>
                <td>{{ u.is_admin ? 'Admin' : 'User' }}</td>
                <td class="text-muted small">{{ groupNames(u) }}</td>
                <td class="text-end text-nowrap">
                  <button (click)="edit(u)" class="btn btn-link btn-sm text-primary p-0 me-2">Edit</button>
                  <button (click)="deleteTarget = u" class="btn btn-link btn-sm text-danger p-0">Delete</button>
                </td>
              </tr>
              <tr *ngIf="filteredUsers().length === 0">
                <td colspan="6" class="text-muted small">No users.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Edit user modal -->
      <div *ngIf="editTarget" class="modal d-block" tabindex="-1" style="background: rgba(0, 0, 0, 0.5);">
        <div class="modal-dialog modal-dialog-centered">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">Edit user</h5>
              <button type="button" class="btn-close" (click)="editTarget = null" aria-label="Close"></button>
            </div>
            <div class="modal-body">
              <div class="mb-2">
                <label class="form-label small text-muted">Username</label>
                <input [value]="editTarget.username" disabled class="form-control form-control-sm" />
              </div>
              <div class="mb-2">
                <label class="form-label small text-muted">Email</label>
                <input [(ngModel)]="editEmail" name="editEmail" class="form-control form-control-sm" />
              </div>
              <div class="form-check mb-2">
                <input
                  class="form-check-input"
                  type="checkbox"
                  [(ngModel)]="editIsAdmin"
                  name="editIsAdmin"
                  id="editIsAdmin"
                />
                <label class="form-check-label small" for="editIsAdmin">Admin</label>
              </div>
              <div class="mb-2" *ngIf="editTarget.source === 'local'">
                <label class="form-label small text-muted">New password</label>
                <input
                  [(ngModel)]="editPassword"
                  name="editPassword"
                  type="password"
                  autocomplete="new-password"
                  placeholder="Leave blank to keep current password"
                  class="form-control form-control-sm"
                />
              </div>
              <div>
                <label class="form-label small text-muted">Groups</label>
                <div class="border rounded p-2" style="max-height: 10rem; overflow-y: auto;">
                  <div *ngFor="let g of groups" class="form-check">
                    <input
                      class="form-check-input"
                      type="checkbox"
                      [checked]="groupCheck[g.id]"
                      (change)="groupCheck[g.id] = $any($event.target).checked"
                    />
                    <label class="form-check-label small">{{ g.name }}</label>
                  </div>
                  <div *ngIf="groups.length === 0" class="text-muted small">No groups defined.</div>
                </div>
              </div>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-secondary btn-sm" (click)="editTarget = null">Cancel</button>
              <button type="button" class="btn btn-primary btn-sm" (click)="saveEdit()">Save</button>
            </div>
          </div>
        </div>
      </div>

      <app-confirm-modal
        *ngIf="deleteTarget"
        title="Delete user"
        [message]="'Delete «' + deleteTarget.username + '»? This cannot be undone.'"
        (confirmed)="confirmDelete()"
        (cancelled)="deleteTarget = null"
      ></app-confirm-modal>
    </div>
  `,
})
export class UsersComponent implements OnInit {
  users: User[] = [];
  groups: Group[] = [];
  search = '';

  username = '';
  email = '';
  password = '';
  source = 'local';
  isAdmin = false;

  editTarget: User | null = null;
  editEmail = '';
  editIsAdmin = false;
  editPassword = '';
  groupCheck: { [groupId: number]: boolean } = {};

  deleteTarget: User | null = null;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.load();
    this.api.listGroups().subscribe((g) => (this.groups = g));
  }

  load(): void {
    this.api.listUsers().subscribe((u) => (this.users = u));
  }

  filteredUsers(): User[] {
    const q = this.search.trim().toLowerCase();
    if (!q) return this.users;
    return this.users.filter(
      (u) => u.username.toLowerCase().includes(q) || u.email.toLowerCase().includes(q)
    );
  }

  groupNames(u: User): string {
    const names = this.groups
      .filter((g) => g.members.some((m) => m.id === u.id))
      .map((g) => g.name);
    return names.length ? names.join(', ') : '—';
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

  edit(u: User): void {
    this.editTarget = u;
    this.editEmail = u.email;
    this.editIsAdmin = u.is_admin;
    this.editPassword = '';
    this.groupCheck = {};
    for (const g of this.groups) {
      this.groupCheck[g.id] = g.members.some((m) => m.id === u.id);
    }
  }

  saveEdit(): void {
    const target = this.editTarget;
    if (!target) return;
    this.api
      .updateUser(target.id, {
        email: this.editEmail.trim(),
        is_admin: this.editIsAdmin,
        password: this.editPassword || undefined,
      })
      .subscribe(() => {
        const groupIds = Object.keys(this.groupCheck)
          .filter((k) => this.groupCheck[Number(k)])
          .map(Number);
        this.api.setUserGroups(target.id, groupIds).subscribe(() => {
          this.editTarget = null;
          this.load();
        });
      });
  }

  confirmDelete(): void {
    const target = this.deleteTarget;
    if (!target) return;
    this.api.deleteUser(target.id).subscribe(() => {
      this.deleteTarget = null;
      this.load();
    });
  }
}
