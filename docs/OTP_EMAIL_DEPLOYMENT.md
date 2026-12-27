# SacredMiles OTP email deployment

For Railway plans that cannot send SMTP, the Flask backend delivers registration and login codes through a signed HTTPS request to a Vercel Python Function. The original SMTP credentials stay on Vercel, where SMTP over port 465 (implicit TLS) or 587 (STARTTLS) is supported. There is no public general-purpose email API.

## Setup

1. Generate a fresh Ed25519 key pair using a secure local cryptographic library. Encode the raw 32-byte private and public keys separately with standard Base64 (44 characters each). Keep the private key secret; do not write it into source code or logs.
2. Original Vercel project, Production environment: configure `EMAIL_RELAY_PUBLIC_KEY` to the public key. Keep existing `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` and `SMTP_USE_SSL` set to correct values for the SMTP provider. Never prefix these with `VITE_`. Deploy the revision containing `api/otp-mail.py`. The first filesystem route in `vercel.json` directs this path to the local Vercel Function before the backend proxy.
3. Railway API service: configure `EMAIL_RELAY_URL` with the original **HTTPS** frontend domain and exact path `/api/otp-mail`; set `EMAIL_RELAY_PRIVATE_KEY` to the private key as a protected secret. These replace the SMTP configuration requirement for Flask, and incomplete/invalid relay configuration fails closed. Do not expose the private key to Vercel or a frontend build. 
4. Once the hosted database and email configuration are present and the backend health check succeeds, disable public-demo mode only after validating real registration and login with a controlled test inbox.

The backend signs the verbatim JSON body containing exactly one mailbox and one verification code, binding it to a timestamp using Ed25519; the relay rejects tampered, unauthorized, or more-than-60-second-old/future requests. HTTPS is mandatory; redirects are refused. The relay builds the fixed message locally, returns only success/failure, and never returns or logs OTPs, recipients, signed headers, or SMTP credentials. The application continues to enforce its existing OTP limits and five-minute verification expiry. SMTP acceptance is not proof of inbox delivery: confirm the test message arrives and the user can verify the code. A replay of a signed request in the short validity window can only resend that same code to that same mailbox; never log signed requests and rotate the private key if compromised.

Local development can keep using SMTP directly by leaving both relay variables empty.
