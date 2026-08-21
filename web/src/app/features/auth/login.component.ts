import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="min-vh-100 d-flex align-items-center justify-content-center bg-light">
      <div class="card shadow-sm" style="max-width: 24rem; width: 100%;">
        <div class="card-body p-4">
          <h1 class="h4 fw-bold text-center mb-4">easy-rfc</h1>
          <form (ngSubmit)="submit()">
            <div class="mb-3">
              <label class="form-label small text-muted">Usuario</label>
              <input
                [(ngModel)]="username"
                name="username"
                autocomplete="username"
                class="form-control"
              />
            </div>
            <div class="mb-3">
              <label class="form-label small text-muted">Contraseña</label>
              <input
                [(ngModel)]="password"
                name="password"
                type="password"
                autocomplete="current-password"
                class="form-control"
              />
            </div>
            <p *ngIf="error" class="text-danger small mb-2">{{ error }}</p>
            <button type="submit" class="btn btn-primary w-100">Entrar</button>
          </form>
        </div>
      </div>
    </div>
  `,
})
export class LoginComponent {
  username = '';
  password = '';
  error = '';

  constructor(
    private auth: AuthService,
    private router: Router,
  ) {}

  submit(): void {
    this.error = '';
    this.auth.login(this.username, this.password).subscribe({
      next: () => this.auth.loadMe().subscribe(() => this.router.navigate(['/documents'])),
      error: () => (this.error = 'Usuario o contraseña incorrectos'),
    });
  }
}
