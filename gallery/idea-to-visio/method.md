During denoiser training, a pretrained image encoder compresses image x to z0 and noise produces zt.
Text encoder conditioning supplies cross-attention keys and values; queries come from latent U-Net features.
Text-to-image inference begins with Gaussian latent noise, reuses a time-conditioned U-Net in reverse updates, and decodes the final latent once.
