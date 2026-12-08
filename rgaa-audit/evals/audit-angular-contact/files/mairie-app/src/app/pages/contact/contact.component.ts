import { Component, inject } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { ToastrService } from 'ngx-toastr';

@Component({
  selector: 'app-contact',
  templateUrl: './contact.component.html',
  styleUrls: ['./contact.component.scss'],
})
export class ContactComponent {
  private fb = inject(FormBuilder);
  private toastr = inject(ToastrService);
  submitted = false;
  form = this.fb.group({
    nom: ['', Validators.required],
    prenom: [''],
    email: ['', [Validators.required, Validators.email]],
    objet: [''],
    message: ['', Validators.required],
  });

  send() {
    this.submitted = true;
    if (this.form.valid) {
      this.toastr.success('Votre message a bien été envoyé');
    }
  }
}
