document.addEventListener("DOMContentLoaded", function () {
  setupLoginModal();
  setupRegistrationValidation();
  setupJobFormValidation();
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

function setupConfirmForms() {
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });
}
