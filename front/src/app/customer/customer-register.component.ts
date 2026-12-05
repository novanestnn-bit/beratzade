import { Component, inject, OnInit, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslateModule, TranslateService } from '@ngx-translate/core';
import { ApiService } from '../services/api.service';
import { ApiErrorMessageService } from '../services/api-error-message.service';
import { LegalLinksComponent } from '../shared/legal-links.component';

@Component({
  selector: 'app-customer-register',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, TranslateModule, LegalLinksComponent],
  template: `
    <div class="auth-page">
      <div class="auth-card">
        <div class="auth-header">
          <h1>{{ 'CUSTOMER_AUTH.REGISTER_TITLE' | translate }}</h1>
          <p>{{ 'CUSTOMER_AUTH.REGISTER_SUBTITLE' | translate }}</p>
        </div>

        @if (success()) {
          <div class="success-banner" data-testid="customer-register-success">{{ success() }}</div>
          <div class="auth-actions-foot">
            <a routerLink="/customer/login" data-testid="customer-register-go-login">{{ 'CUSTOMER_AUTH.GO_LOGIN' | translate }}</a>
          </div>
        } @else {
          <form [formGroup]="form" (ngSubmit)="onSubmit()" data-testid="customer-register-form">
            <div class="form-group">
              <label for="full_name">{{ 'CUSTOMER_AUTH.FULL_NAME' | translate }}</label>
              <input
                id="full_name"
                type="text"
                formControlName="full_name"
                [placeholder]="'CUSTOMER_AUTH.FULL_NAME_PLACEHOLDER' | translate"
                autocomplete="name"
                data-testid="customer-register-name"
              >
            </div>
            <div class="form-group">
              <label for="email">{{ 'AUTH.EMAIL' | translate }}</label>
              <input
                id="email"
                type="email"
                formControlName="email"
                [placeholder]="'AUTH.EMAIL_PLACEHOLDER' | translate"
                autocomplete="email"
                data-testid="customer-register-email"
              >
            </div>
            <div class="form-group">
              <label for="password">{{ 'AUTH.PASSWORD' | translate }}</label>
              <input
                id="password"
                type="password"
                formControlName="password"
                [placeholder]="'AUTH.PASSWORD_PLACEHOLDER' | translate"
                autocomplete="new-password"
                data-testid="customer-register-password"
              >
            </div>
            @if (error()) {
              <div class="error-banner" data-testid="customer-register-error">{{ error() }}</div>
            }
            <button type="submit" class="btn-submit" [disabled]="form.invalid || loading()" data-testid="customer-register-submit">
              {{ loading() ? ('AUTH.CREATING_ACCOUNT' | translate) : ('AUTH.CREATE_ACCOUNT' | translate) }}
            </button>
          </form>
        }

        <div class="auth-actions-foot">
          <a routerLink="/customer/login">{{ 'CUSTOMER_AUTH.HAVE_ACCOUNT' | translate }}</a>
          <span class="auth-foot-sep" aria-hidden="true">Â·</span>
          <a routerLink="/login">{{ 'CUSTOMER_AUTH.BACK_STAFF_LOGIN' | translate }}</a>
          @if (legalTermsUrl() || legalPrivacyUrl()) {
            <span class="auth-foot-sep" aria-hidden="true">Â·</span>
            <app-legal-links [inline]="true" [termsUrl]="legalTermsUrl()" [privacyUrl]="legalPrivacyUrl()" />
          }
        </div>
      </div>
    </div>
  `,
  styles: [`
    .auth-page {
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: clamp(1rem, 5vw, 3rem);
      color: #1d1d1f;
      background: radial-gradient(ellipse at top, #fff 0%, #f5f5f7 72%);
    }
    .auth-card {
      width: 100%;
      max-width: 440px;
      background: #fff;
      border: 1px solid #e8e8ed;
      border-radius: 24px;
      box-shadow: 0 18px 55px rgba(0,0,0,.07);
      padding: clamp(1.5rem, 6vw, 2.75rem);
    }
    .auth-header { text-align: center; margin-bottom: 2rem; }
    .auth-header h1 { font-size: clamp(1.8rem, 5vw, 2.2rem); letter-spacing: -.04em; font-weight: 650; color: #1d1d1f; margin-bottom: .5rem; }
    .auth-header p { color: #6e6e73; font-size: .96rem; }
    .form-group { margin-bottom: var(--space-4); }
    .form-group label { display: block; margin-bottom: .5rem; font-weight: 550; color: #1d1d1f; }
    .form-group input {
      width: 100%;
      padding: var(--space-3);
      border: 1px solid #d2d2d7;
      border-radius: 12px;
      font-size: 1rem;
      background: #fff;
      color: #1d1d1f;
      outline: none;
      transition: border-color .18s, box-shadow .18s;
    }
    .form-group input:focus { border-color: #06c; box-shadow: 0 0 0 4px rgba(0,102,204,.13); }
    .error-banner {
      background: #fff1f0;
      color: #a61b1b;
      padding: var(--space-3) var(--space-4);
      border-radius: 12px;
      font-size: 0.875rem;
      margin-bottom: var(--space-4);
    }
    .success-banner {
      background: #effaf1;
      color: #248a3d;
      padding: var(--space-3) var(--space-4);
      border-radius: 12px;
      font-size: 0.9375rem;
      margin-bottom: var(--space-4);
    }
    .btn-submit {
      width: 100%;
      padding: var(--space-4);
      background: #0071e3;
      color: white;
      border: none;
      border-radius: 12px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: background .18s, transform .18s;
    }
    .btn-submit:hover:not(:disabled) { background: #0077ed; transform: translateY(-1px); }
    .btn-submit:disabled { opacity: 0.6; cursor: not-allowed; }
    .auth-actions-foot {
      margin-top: var(--space-5);
      text-align: center;
      font-size: 0.9375rem;
      color: #6e6e73;
      line-height: 1.6;
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      align-items: baseline;
      row-gap: var(--space-2);
    }
    .auth-actions-foot > a {
      color: #06c;
      font-weight: 500;
      text-decoration: none;
    }
    .auth-actions-foot > a:hover { text-decoration: underline; }
    .auth-foot-sep { margin: 0 var(--space-2); user-select: none; }
  `],
})
export class CustomerRegisterComponent implements OnInit {
  private fb = inject(FormBuilder);
  private api = inject(ApiService);
  private apiErr = inject(ApiErrorMessageService);
  private translate = inject(TranslateService);

  legalTermsUrl = signal<string | null>(null);
  legalPrivacyUrl = signal<string | null>(null);
  error = signal('');
  success = signal('');
  loading = signal(false);

  form = this.fb.group({
    full_name: [''],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
  });

  ngOnInit(): void {
    this.api.getPublicLegalUrls().subscribe({
      next: (u) => {
        this.legalTermsUrl.set(u.terms_of_service_url ?? null);
        this.legalPrivacyUrl.set(u.privacy_policy_url ?? null);
      },
      error: () => {},
    });
  }

  onSubmit(): void {
    if (!this.form.valid) return;
    this.error.set('');
    this.loading.set(true);
    const full_name = this.form.get('full_name')?.value?.trim() || undefined;
    const email = this.form.get('email')?.value ?? '';
    const password = this.form.get('password')?.value ?? '';
    this.api.customerRegister({ email, password, full_name }).subscribe({
      next: () => {
        this.loading.set(false);
        this.success.set(this.translate.instant('CUSTOMER_AUTH.REGISTER_SUCCESS'));
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(this.apiErr.fromHttpError(err, 'AUTH.LOGIN_FAILED'));
      },
    });
  }
}
