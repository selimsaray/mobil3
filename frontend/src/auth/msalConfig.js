export const msalConfig = {
  auth: {
    clientId: "8f628fda-e39a-47d2-96b9-5f6fd543296d", // Azure'dan kopyalayin
    authority: "https://login.microsoftonline.com/946412b5-7e29-4dc7-9277-1d0165d3b21b",
    redirectUri: window.location.origin, // Otomatik
  },
  cache: {
    cacheLocation: "sessionStorage",
    storeAuthStateInCookie: false,
  }
};

export const loginRequest = {
  scopes: ["User.Read", "openid", "profile", "email"]
};




