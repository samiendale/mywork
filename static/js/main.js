document.addEventListener("DOMContentLoaded", function () {
  setupLoginModal();
  setupRegistrationValidation();
  setupJobFormValidation();
  setupApplyFormValidation();
  setupConfirmForms();
});

function setupLoginModal() {
  var modal = document.getElementById("login-modal");
  if (!modal) {
    return;
  }

  function openModal() {
    modal.hidden = false;
    var usernameInput = modal.querySelector('input[name="username"]');
    if (usernameInput) {
      usernameInput.focus();
    }
  }

  function closeModal() {
    modal.hidden = true;
  }

  document.querySelectorAll("[data-open-login]").forEach(function (element) {
    element.addEventListener("click", function (event) {
      event.preventDefault();
      openModal();
    });
  });

  document.querySelectorAll("[data-close-modal]").forEach(function (element) {
    element.addEventListener("click", closeModal);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !modal.hidden) {
      closeModal();
    }
  });

  if (new URLSearchParams(window.location.search).has("login")) {
    openModal();
  }
}

function setupRegistrationValidation() {
  var form = document.getElementById("register-form");
  if (!form) {
    return;
  }

  var password1 = form.querySelector("#id_password1");
  var password2 = form.querySelector("#id_password2");

  if (!password1 || !password2) {
    return;
  }

  password1.addEventListener("input", function () {
    password1.setCustomValidity("");
    password2.setCustomValidity("");
  });

  password2.addEventListener("input", function () {
    password2.setCustomValidity("");
  });

  form.addEventListener("submit", function (event) {
    if (password1.value.length < 8) {
      password1.setCustomValidity("Password must be at least 8 characters.");
    } else {
      password1.setCustomValidity("");
    }

    if (password1.value !== password2.value) {
      password2.setCustomValidity("Passwords do not match.");
    } else {
      password2.setCustomValidity("");
    }

    if (!form.checkValidity()) {
      event.preventDefault();
      form.reportValidity();
    }
  });
}

function setupJobFormValidation() {
  var form = document.getElementById("job-form");
  if (!form) {
    return;
  }

  var salaryLow = form.querySelector("#id_salary_low");
  var salaryHigh = form.querySelector("#id_salary_high");

  if (!salaryLow || !salaryHigh) {
    return;
  }

  salaryLow.addEventListener("input", function () {
    salaryHigh.setCustomValidity("");
  });

  salaryHigh.addEventListener("input", function () {
    salaryHigh.setCustomValidity("");
  });

  form.addEventListener("submit", function (event) {
    if (Number(salaryHigh.value) < Number(salaryLow.value)) {
      salaryHigh.setCustomValidity(
        "Maximum salary must be greater than or equal to minimum salary."
      );
    } else {
      salaryHigh.setCustomValidity("");
    }

    if (!form.checkValidity()) {
      event.preventDefault();
      form.reportValidity();
    }
  });
}

function setupApplyFormValidation() {
  var form = document.getElementById("apply-form");
  if (!form) {
    return;
  }

  var resume = form.querySelector("#id_resume");
  var passingYear = form.querySelector("#id_passing_year");
  var yearsExperience = form.querySelector("#id_years_experience");
  var allowedExtensions = [".pdf", ".doc", ".docx"];
  var maxResumeSize = 5 * 1024 * 1024;

  if (!resume) {
    return;
  }

  function validateResume() {
    resume.setCustomValidity("");
    var file = resume.files[0];
    if (!file) {
      return;
    }
    var name = file.name.toLowerCase();
    var allowed = allowedExtensions.some(function (ext) {
      return name.slice(-ext.length) === ext;
    });
    if (!allowed) {
      resume.setCustomValidity("Resume must be a PDF, DOC or DOCX file.");
    } else if (file.size === 0) {
      resume.setCustomValidity("The uploaded resume file is empty.");
    } else if (file.size > maxResumeSize) {
      resume.setCustomValidity("Resume must be 5 MB or smaller.");
    }
  }

  function validatePassingYear() {
    if (!passingYear) {
      return;
    }
    passingYear.setCustomValidity("");
    var currentYear = new Date().getFullYear();
    var year = Number(passingYear.value);
    if (passingYear.value && (year < 1950 || year > currentYear)) {
      passingYear.setCustomValidity(
        "Passing year must be between 1950 and " + currentYear + "."
      );
    }
  }

  function validateYearsExperience() {
    if (!yearsExperience) {
      return;
    }
    yearsExperience.setCustomValidity("");
    if (yearsExperience.value && Number(yearsExperience.value) > 50) {
      yearsExperience.setCustomValidity(
        "Years of experience must be 50 or less."
      );
    }
  }

  resume.addEventListener("change", validateResume);
  if (passingYear) {
    passingYear.addEventListener("input", validatePassingYear);
  }
  if (yearsExperience) {
    yearsExperience.addEventListener("input", validateYearsExperience);
  }

  form.addEventListener("submit", function (event) {
    validateResume();
    validatePassingYear();
    validateYearsExperience();
    if (!form.checkValidity()) {
      event.preventDefault();
      form.reportValidity();
    }
  });
}

function setupConfirmForms() {
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });
}
