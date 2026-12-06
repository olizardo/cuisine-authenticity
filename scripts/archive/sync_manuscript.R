#!/usr/bin/env Rscript
#' Synchronize Google Drive Manuscript with Local Tables and Figures
#' Cuisine Authenticity Project
#'
#' Strictly conforms to global AGENTS guidelines:
#' In-place OpenXML table and figure injection, Alegreya Sans typography,
#' APA 7th table standards, and automated scratch file cleanup.

suppressPackageStartupMessages({
  library(googledrive)
  library(here)
})
