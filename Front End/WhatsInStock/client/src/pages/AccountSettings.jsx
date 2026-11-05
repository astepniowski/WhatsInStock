
import { useEffect, useState } from "react";

const API = "/api/v1";

// PasswordField is defined OUTSIDE AccountSettings.
// This prevents React from remounting the input after every keystroke.
function PasswordField({
  label,
  value,
  onChange,
  visible,
  onToggle,
  placeholder,
  autoComplete,
}) {
  return (
    <div className="account-settings-field">
      <label>{label}</label>

      <div className="account-settings-password-input">
        <input
          type={visible ? "text" : "password"}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          autoComplete={autoComplete}
        />

        <button
          type="button"
          className="account-settings-show-password"
          onClick={onToggle}
        >
          {visible ? "Hide" : "Show"}
        </button>
      </div>
    </div>
  );
}

function AccountSettings({ onClose }) {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [profileError, setProfileError] = useState("");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [passwordLoading, setPasswordLoading] = useState(false);
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordError, setPasswordError] = useState("");

  useEffect(() => {
    loadProfile();
  }, []);

  async function loadProfile() {
    setLoading(true);
    setProfileError("");

    try {
      const token = localStorage.getItem("whatsinstock_access_token");

      const response = await fetch(`${API}/users/me`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to load account information."
        );
      }

      setProfile(data);
    } catch (error) {
      setProfileError(
        error.message || "Unable to load account information."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handlePasswordChange(event) {
    event.preventDefault();

    setPasswordMessage("");
    setPasswordError("");

    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordError("Please complete all password fields.");
      return;
    }

    if (newPassword.length < 8) {
      setPasswordError(
        "Your new password must contain at least 8 characters."
      );
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordError("Your new passwords do not match.");
      return;
    }

    if (currentPassword === newPassword) {
      setPasswordError(
        "Your new password must be different from your current password."
      );
      return;
    }

    setPasswordLoading(true);

    try {
      const token = localStorage.getItem("whatsinstock_access_token");

      const response = await fetch(`${API}/users/me/password`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to update your password."
        );
      }

      setPasswordMessage(
        "Your password was successfully updated."
      );

      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");

    } catch (error) {
      setPasswordError(
        error.message || "Unable to update your password."
      );
    } finally {
      setPasswordLoading(false);
    }
  }

  function formatDate(dateString) {
    if (!dateString) {
      return "Not available";
    }

    const date = new Date(dateString);

    if (Number.isNaN(date.getTime())) {
      return dateString;
    }

    return date.toLocaleDateString(undefined, {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  }

  return (
    <div
      className="account-settings-backdrop"
      onClick={onClose}
    >
      <section
        className="account-settings-modal"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="account-settings-header">
          <div>
            <h2>Account Settings</h2>
            <p>Manage your profile and account security.</p>
          </div>

          <button
            type="button"
            className="account-settings-close"
            onClick={onClose}
            aria-label="Close account settings"
          >
            ×
          </button>
        </div>

        <div className="account-settings-content">

          {/* PROFILE INFORMATION */}

          <section className="account-settings-card">
            <div className="account-settings-section-heading">
              <div>
                <h3>Profile Information</h3>
                <p>
                  Your account details and access information.
                </p>
              </div>
            </div>

            {loading ? (
              <p className="account-settings-muted">
                Loading account information...
              </p>
            ) : profileError ? (
              <div className="account-settings-error">
                {profileError}
              </div>
            ) : profile ? (
              <div className="account-settings-profile-grid">

                <div className="account-settings-info-item">
                  <span>Username</span>
                  <strong>{profile.username}</strong>
                </div>

                <div className="account-settings-info-item">
                  <span>Account ID</span>
                  <strong>{profile.id}</strong>
                </div>

                <div className="account-settings-info-item">
                  <span>Role</span>
                  <strong className="account-settings-role">
                    {profile.role}
                  </strong>
                </div>

                <div className="account-settings-info-item">
                  <span>Account Status</span>
                  <strong
                    className={
                      profile.is_active
                        ? "account-settings-status active"
                        : "account-settings-status inactive"
                    }
                  >
                    {profile.is_active ? "Active" : "Inactive"}
                  </strong>
                </div>

                <div className="account-settings-info-item">
                  <span>Account Created</span>
                  <strong>
                    {formatDate(profile.created_at)}
                  </strong>
                </div>

              </div>
            ) : null}
          </section>

          {/* CHANGE PASSWORD */}

          <section className="account-settings-card">
            <div className="account-settings-section-heading">
              <div>
                <h3>Change Password</h3>
                <p>
                  Update your password to help keep your account secure.
                </p>
              </div>
            </div>

            <form onSubmit={handlePasswordChange}>

              <PasswordField
                label="Current Password"
                value={currentPassword}
                onChange={setCurrentPassword}
                visible={showCurrentPassword}
                onToggle={() =>
                  setShowCurrentPassword((previous) => !previous)
                }
                placeholder="Enter your current password"
                autoComplete="current-password"
              />

              <PasswordField
                label="New Password"
                value={newPassword}
                onChange={setNewPassword}
                visible={showNewPassword}
                onToggle={() =>
                  setShowNewPassword((previous) => !previous)
                }
                placeholder="Enter your new password"
                autoComplete="new-password"
              />

              <PasswordField
                label="Confirm New Password"
                value={confirmPassword}
                onChange={setConfirmPassword}
                visible={showConfirmPassword}
                onToggle={() =>
                  setShowConfirmPassword((previous) => !previous)
                }
                placeholder="Confirm your new password"
                autoComplete="new-password"
              />

              <p className="account-settings-password-requirement">
                Your new password must contain at least 8 characters.
              </p>

              {passwordError && (
                <div className="account-settings-error" role="alert">
                  {passwordError}
                </div>
              )}

              {passwordMessage && (
                <div className="account-settings-success" role="status">
                  {passwordMessage}
                </div>
              )}

              <div className="account-settings-actions">
                <button
                  type="submit"
                  className="account-settings-save"
                  disabled={passwordLoading}
                >
                  {passwordLoading
                    ? "Updating..."
                    : "Update Password"}
                </button>
              </div>

            </form>
          </section>

        </div>

        <div className="account-settings-footer">
          <button type="button" onClick={onClose}>
            Close
          </button>
        </div>

      </section>
    </div>
  );
}

export default AccountSettings;
