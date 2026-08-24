import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';

@Component({
  selector: 'app-ldap',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <div class="mx-auto" style="max-width: 40rem;">
      <h2 class="h5 fw-semibold mb-3">Autenticación LDAP</h2>
      <form (ngSubmit)="save()" class="card card-body p-3" autocomplete="off">
        <div class="form-check form-switch mb-3">
          <input
            class="form-check-input"
            type="checkbox"
            [(ngModel)]="enabled"
            name="enabled"
            id="ldapEnabled"
          />
          <label class="form-check-label" for="ldapEnabled">Habilitar LDAP</label>
        </div>

        <div class="mb-3">
          <label class="form-label small text-muted">Servidor</label>
          <input
            [(ngModel)]="server"
            name="server"
            placeholder="ldap.juntadeandalucia.es"
            class="form-control form-control-sm"
          />
          <div class="form-check mt-1">
            <input class="form-check-input" type="checkbox" [(ngModel)]="useSsl" name="useSsl" id="ldapUseSsl" />
            <label class="form-check-label small" for="ldapUseSsl">Usar SSL (ldaps)</label>
          </div>
        </div>

        <div class="mb-3">
          <label class="form-label small text-muted">Base DN</label>
          <input
            [(ngModel)]="baseDn"
            name="baseDn"
            placeholder="o=empleados,o=juntadeandalucia,c=es"
            class="form-control form-control-sm"
          />
        </div>

        <div class="row g-2">
          <div class="col">
            <label class="form-label small text-muted">Bind DN (usuario de servicio)</label>
            <input
              [(ngModel)]="bindDn"
              name="bindDn"
              placeholder="uid=USUARIO,o=...,o=empleados,o=juntadeandalucia,c=es"
              class="form-control form-control-sm"
            />
          </div>
          <div class="col">
            <label class="form-label small text-muted">Contraseña de bind</label>
            <input
              [(ngModel)]="bindPassword"
              name="bindPassword"
              type="password"
              autocomplete="new-password"
              class="form-control form-control-sm"
            />
            <div class="form-text small">Déjalo en blanco para no cambiarla.</div>
          </div>
        </div>

        <div class="mb-3 mt-2">
          <label class="form-label small text-muted">Filtro de usuario</label>
          <input
            [(ngModel)]="userFilter"
            name="userFilter"
            placeholder="(uid={username})"
            class="form-control form-control-sm"
          />
          <div class="form-text small">El marcador &#123;username&#125; se sustituye por el usuario.</div>
        </div>

        <button type="submit" class="btn btn-primary btn-sm">Guardar</button>
        <p *ngIf="saved" class="text-success small mt-2 mb-0">Configuración guardada.</p>
      </form>
    </div>
  `,
})
export class LdapComponent implements OnInit {
  enabled = false;
  server = '';
  useSsl = false;
  baseDn = '';
  bindDn = '';
  bindPassword = '';
  userFilter = '';
  saved = false;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.api.getLdapSettings().subscribe((s) => {
      this.enabled = s['ldap.enabled'] === 'true';
      this.server = s['ldap.server'] ?? '';
      this.useSsl = s['ldap.use_ssl'] === 'true';
      this.baseDn = s['ldap.base_dn'] ?? '';
      this.bindDn = s['ldap.bind_dn'] ?? '';
      this.bindPassword = '';
      this.userFilter = s['ldap.user_filter'] ?? '';
    });
  }

  save(): void {
    this.saved = false;
    this.api
      .updateLdapSettings({
        'ldap.enabled': this.enabled ? 'true' : 'false',
        'ldap.server': this.server,
        'ldap.use_ssl': this.useSsl ? 'true' : 'false',
        'ldap.base_dn': this.baseDn,
        'ldap.bind_dn': this.bindDn,
        'ldap.bind_password': this.bindPassword,
        'ldap.user_filter': this.userFilter,
      })
      .subscribe(() => {
        this.saved = true;
        this.bindPassword = '';
      });
  }
}
